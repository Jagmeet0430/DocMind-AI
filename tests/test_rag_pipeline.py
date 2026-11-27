import os
from pathlib import Path
import tempfile
import unittest
from types import SimpleNamespace
from unittest.mock import call, patch

from langchain_core.documents import Document
from langchain_core.embeddings import Embeddings

from rag.chunker import chunk_documents
from rag.config import (
    FALLBACK_MODEL,
    MODEL_NAME,
    _configured_value,
    get_api_key,
    get_api_key_diagnostics,
)
from rag.embedder import build_vector_store, load_vector_store
from rag.generator import GeminiGenerationError, generate_answer
from rag.loader import load_multiple_pdfs
from rag.retriever import retrieve_relevant_chunks
from rag.utils import safe_error_message


class UploadedFile:
    def __init__(self, name, content):
        self.name = name
        self.content = content

    def getvalue(self):
        return self.content


class ConfigurationTests(unittest.TestCase):
    def test_dotenv_model_setting_beats_process_environment(self):
        with (
            patch(
                "rag.config._DOTENV_VALUES",
                {"GEMINI_PRIMARY_MODEL": "dotenv-model"},
            ),
            patch.dict(
                os.environ,
                {"GEMINI_PRIMARY_MODEL": "process-model"},
                clear=True,
            ),
        ):
            self.assertEqual(
                _configured_value("GEMINI_PRIMARY_MODEL", "default-model"),
                "dotenv-model",
            )

    def test_dotenv_value_beats_stale_process_values(self):
        with (
            patch("rag.config._DOTENV_VALUES", {"GOOGLE_API_KEY": "dotenv-key"}),
            patch.dict(
                os.environ,
                {
                    "GEMINI_API_KEY": "stale-gemini-key",
                    "GOOGLE_API_KEY": "stale-google-key",
                },
                clear=True,
            ),
        ):
            self.assertEqual(get_api_key(), "dotenv-key")

    def test_gemini_name_has_precedence_within_dotenv(self):
        with patch(
            "rag.config._DOTENV_VALUES",
            {"GEMINI_API_KEY": "gemini-key", "GOOGLE_API_KEY": "google-key"},
        ):
            self.assertEqual(get_api_key(), "gemini-key")

    def test_process_environment_is_fallback(self):
        with (
            patch("rag.config._DOTENV_VALUES", {}),
            patch.dict(
                os.environ,
                {"GEMINI_API_KEY": "gemini-key", "GOOGLE_API_KEY": "google-key"},
                clear=True,
            ),
        ):
            self.assertEqual(get_api_key(), "gemini-key")

    def test_missing_key_has_actionable_error(self):
        with (
            patch("rag.config._DOTENV_VALUES", {}),
            patch.dict(os.environ, {}, clear=True),
        ):
            with self.assertRaisesRegex(
                RuntimeError, "GEMINI_API_KEY or GOOGLE_API_KEY"
            ):
                get_api_key()

    def test_whitespace_and_literal_quotes_are_rejected(self):
        for value in (" key-with-space ", '"key-with-quotes"', "key\nwith-newline"):
            with self.subTest(value_kind=repr(value)):
                with (
                    patch("rag.config._DOTENV_VALUES", {}),
                    patch.dict(os.environ, {"GEMINI_API_KEY": value}, clear=True),
                ):
                    with self.assertRaisesRegex(RuntimeError, "whitespace|quote"):
                        get_api_key()

    def test_diagnostics_and_errors_never_expose_key(self):
        secret = "not-a-real-test-secret"
        with (
            patch("rag.config._DOTENV_VALUES", {"GEMINI_API_KEY": secret}),
            patch.dict(os.environ, {}, clear=True),
        ):
            diagnostics = get_api_key_diagnostics()
            self.assertEqual(diagnostics["source"], ".env")
            self.assertNotIn(secret, repr(diagnostics))
            self.assertEqual(
                safe_error_message(RuntimeError(f"request failed: {secret}")),
                "request failed: [REDACTED]",
            )


class IngestionTests(unittest.TestCase):
    def test_empty_pdf_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "empty"):
            load_multiple_pdfs([UploadedFile("empty.pdf", b"")])

    def test_valid_pdf_metadata_and_temporary_cleanup(self):
        upload = UploadedFile("manual.pdf", b"pdf bytes")
        document = Document(page_content="retrievable text", metadata={"page": 0})

        with patch("rag.loader.PyPDFLoader") as loader:
            loader.return_value.load.return_value = [document]
            result = load_multiple_pdfs([upload])

        self.assertEqual(len(result), 1)
        self.assertEqual(result[0].metadata["source"], "manual.pdf")
        self.assertEqual(len(result[0].metadata["file_hash"]), 64)
        self.assertFalse(Path(loader.call_args.args[0]).exists())

    def test_duplicate_pdf_content_is_loaded_once(self):
        uploads = [
            UploadedFile("first.pdf", b"same pdf"),
            UploadedFile("second.pdf", b"same pdf"),
        ]
        document = Document(page_content="text", metadata={"page": 0})

        with patch("rag.loader.PyPDFLoader") as loader:
            loader.return_value.load.return_value = [document]
            result = load_multiple_pdfs(uploads)

        self.assertEqual(loader.call_count, 1)
        self.assertEqual(len(result), 1)

    def test_chunking_filters_empty_text_and_preserves_metadata(self):
        chunks = chunk_documents(
            [
                Document(page_content="   ", metadata={"source": "empty.pdf"}),
                Document(
                    page_content="Useful document text for a focused chunk test.",
                    metadata={"source": "manual.pdf", "page": 2},
                ),
            ],
            chunk_size=16,
            chunk_overlap=4,
        )

        self.assertTrue(chunks)
        self.assertTrue(all(chunk.page_content.strip() for chunk in chunks))
        self.assertTrue(all(chunk.metadata["source"] == "manual.pdf" for chunk in chunks))
        self.assertTrue(all(chunk.metadata["page"] == 2 for chunk in chunks))
        self.assertTrue(all("start_index" in chunk.metadata for chunk in chunks))

    def test_chunk_overlap_must_be_less_than_chunk_size(self):
        with self.assertRaisesRegex(ValueError, "Chunk overlap"):
            chunk_documents([], chunk_size=10, chunk_overlap=10)


class AnswerTests(unittest.TestCase):
    def test_empty_retrieval_returns_grounded_fallback_without_api_call(self):
        with patch("rag.generator.get_llm") as get_llm:
            result = generate_answer("What is in the document?", [])

        get_llm.assert_not_called()
        self.assertEqual(result["sources"], [])
        self.assertIn("couldn't find", result["answer"])


class SimulatedHTTPError(Exception):
    def __init__(self, status, retry_after=None, message=None):
        super().__init__(message or f"HTTP {status} simulated failure")
        self.code = status
        headers = {"Retry-After": str(retry_after)} if retry_after is not None else {}
        self.response = SimpleNamespace(status_code=status, headers=headers)


class FakeLLM:
    def __init__(self, *responses):
        self.responses = list(responses)
        self.prompts = []

    def invoke(self, prompt):
        self.prompts.append(prompt)
        response = self.responses.pop(0)
        if isinstance(response, Exception):
            raise response
        return SimpleNamespace(content=response)


class GenerationResilienceTests(unittest.TestCase):
    def setUp(self):
        self.models = {
            MODEL_NAME: FakeLLM(),
            FALLBACK_MODEL: FakeLLM(),
        }
        self.document = Document(
            page_content="The observatory opened in 1984.",
            metadata={"source": "history.pdf", "page": 0},
        )

    def _generate(self):
        with (
            patch(
                "rag.generator.get_llm",
                side_effect=lambda model: self.models[model],
            ) as get_llm,
            patch("rag.generator.time.sleep") as sleep,
            patch("rag.generator.random.uniform", return_value=0),
        ):
            result = generate_answer("When did it open?", [self.document])
        return result, get_llm, sleep

    def test_normal_success_calls_primary_once(self):
        self.models[MODEL_NAME] = FakeLLM("It opened in 1984.")

        result, get_llm, _ = self._generate()

        self.assertEqual(result["answer"], "It opened in 1984.")
        get_llm.assert_called_once_with(MODEL_NAME)

    def test_retry_after_503_reuses_the_original_prompt(self):
        self.models[MODEL_NAME] = FakeLLM(
            SimulatedHTTPError(503),
            "It opened in 1984.",
        )

        result, get_llm, sleep = self._generate()

        self.assertEqual(result["answer"], "It opened in 1984.")
        self.assertEqual(get_llm.call_args_list, [call(MODEL_NAME)] * 2)
        self.assertEqual(
            self.models[MODEL_NAME].prompts[0],
            self.models[MODEL_NAME].prompts[1],
        )
        self.assertIn("The observatory opened in 1984.", self.models[MODEL_NAME].prompts[0])
        self.assertIn("When did it open?", self.models[MODEL_NAME].prompts[0])
        sleep.assert_called_once()

    def test_500_and_502_are_retried(self):
        for status in (500, 502):
            with self.subTest(status=status):
                self.models[MODEL_NAME] = FakeLLM(
                    SimulatedHTTPError(status),
                    "It opened in 1984.",
                )

                result, get_llm, sleep = self._generate()

                self.assertEqual(result["answer"], "It opened in 1984.")
                self.assertEqual(get_llm.call_count, 2)
                sleep.assert_called_once()

    def test_primary_exhaustion_uses_fallback_with_same_prompt(self):
        self.models[MODEL_NAME] = FakeLLM(
            SimulatedHTTPError(503),
            SimulatedHTTPError(503),
        )
        self.models[FALLBACK_MODEL] = FakeLLM("It opened in 1984.")

        result, get_llm, _ = self._generate()

        self.assertEqual(result["answer"], "It opened in 1984.")
        self.assertEqual(
            [call.args[0] for call in get_llm.call_args_list],
            [MODEL_NAME, MODEL_NAME, FALLBACK_MODEL],
        )
        self.assertEqual(
            self.models[MODEL_NAME].prompts[0],
            self.models[FALLBACK_MODEL].prompts[0],
        )

    def test_gateway_timeout_uses_fallback_without_retrying(self):
        self.models[MODEL_NAME] = FakeLLM(SimulatedHTTPError(504))
        self.models[FALLBACK_MODEL] = FakeLLM("It opened in 1984.")

        result, get_llm, sleep = self._generate()

        self.assertEqual(result["answer"], "It opened in 1984.")
        self.assertEqual(
            [call.args[0] for call in get_llm.call_args_list],
            [MODEL_NAME, FALLBACK_MODEL],
        )
        sleep.assert_not_called()

    def test_all_models_unavailable_stop_after_four_total_attempts(self):
        self.models[MODEL_NAME] = FakeLLM(
            SimulatedHTTPError(503),
            SimulatedHTTPError(503),
        )
        self.models[FALLBACK_MODEL] = FakeLLM(
            SimulatedHTTPError(503),
            SimulatedHTTPError(503),
        )

        with (
            patch(
                "rag.generator.get_llm",
                side_effect=lambda model: self.models[model],
            ) as get_llm,
            patch("rag.generator.time.sleep"),
            patch("rag.generator.random.uniform", return_value=0),
        ):
            with self.assertRaisesRegex(GeminiGenerationError, "after 4 attempts"):
                generate_answer("When did it open?", [self.document])

        self.assertEqual(get_llm.call_count, 4)

    def test_invalid_key_error_does_not_retry_or_fallback(self):
        cases = (
            (400, None, "HTTP 400"),
            (400, "400 INVALID_ARGUMENT API_KEY_INVALID", "API key"),
            (401, None, "HTTP 401"),
        )
        for status, message, expected in cases:
            with self.subTest(status=status, message=message):
                self.models[MODEL_NAME] = FakeLLM(
                    SimulatedHTTPError(status, message=message)
                )

                with (
                    patch(
                        "rag.generator.get_llm",
                        side_effect=lambda model: self.models[model],
                    ) as get_llm,
                    patch("rag.generator.time.sleep") as sleep,
                ):
                    with self.assertRaisesRegex(
                        GeminiGenerationError, expected
                    ):
                        generate_answer("When did it open?", [self.document])

                get_llm.assert_called_once_with(MODEL_NAME)
                sleep.assert_not_called()

    def test_rate_limit_respects_retry_after(self):
        self.models[MODEL_NAME] = FakeLLM(
            SimulatedHTTPError(429, retry_after=2),
            "It opened in 1984.",
        )

        result, _, sleep = self._generate()

        self.assertEqual(result["answer"], "It opened in 1984.")
        sleep.assert_called_once_with(2.0)


class LocalEmbeddings(Embeddings):
    def embed_documents(self, texts):
        return [self.embed_query(text) for text in texts]

    def embed_query(self, text):
        return [1.0, 0.0] if "copper" in text.lower() else [0.0, 1.0]


class PersistenceTests(unittest.TestCase):
    def test_faiss_index_persists_and_skips_duplicate_files(self):
        documents = [
            Document(
                page_content="Copper is a conductive metal.",
                metadata={"source": "facts.pdf", "file_hash": "file-a"},
            ),
            Document(
                page_content="Blue is a color.",
                metadata={"source": "colors.pdf", "file_hash": "file-b"},
            ),
        ]
        with tempfile.TemporaryDirectory() as temp_dir:
            with (
                patch("rag.embedder.VECTOR_STORE_DIR", Path(temp_dir) / "index"),
                patch(
                    "rag.embedder.get_embedding_model",
                    return_value=LocalEmbeddings(),
                ),
            ):
                store = build_vector_store(documents)
                self.assertEqual(store.index.ntotal, 2)

                store = build_vector_store(documents)
                self.assertEqual(store.index.ntotal, 2)

                restored = load_vector_store()
                matches = retrieve_relevant_chunks("Tell me about copper", restored)

        self.assertEqual(matches[0].metadata["source"], "facts.pdf")


if __name__ == "__main__":
    unittest.main()
