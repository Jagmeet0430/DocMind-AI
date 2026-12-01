import math
import sys

from rag.config import (
    EMBEDDING_MODEL,
    FALLBACK_MODEL,
    MODEL_NAME,
    get_api_key,
    get_api_key_diagnostics,
    redact_api_key,
)


def describe_error(error):
    message = redact_api_key(error)
    normalized = message.upper()
    if "API_KEY_INVALID" in normalized or "API KEY NOT VALID" in normalized:
        return (
            "Google rejected the configured key. Re-copy or create a current key "
            "in AI Studio, then verify its Generative Language API restrictions."
        )
    if "API_KEY_SERVICE_BLOCKED" in normalized:
        return (
            "Google blocked this key for the requested API. Allow the Generative "
            "Language API in the key's API restrictions."
        )
    if "API_KEY_IP_ADDRESS_BLOCKED" in normalized:
        return (
            "Google blocked this caller IP. Update the key's server IP "
            "restrictions to include this machine's outbound IP."
        )
    return message


def report_credential():
    diagnostics = get_api_key_diagnostics()
    if not diagnostics["configured"]:
        print("Credential: MISSING; set one key in the project .env.")
        return False

    print(
        "Credential metadata only: "
        f"source={diagnostics['source']}, "
        f"variable={diagnostics['variable']}, "
        f"characters={diagnostics['length']}, "
        f"legacy_key_shape={diagnostics['classic_key_format']}, "
        f"whitespace={diagnostics['surrounding_whitespace'] or diagnostics['internal_whitespace']}, "
        f"literal_quotes={diagnostics['literal_quote_characters']}, "
        f"stale_process_value_ignored={diagnostics['stale_process_value_ignored']}"
    )
    if diagnostics["stale_process_value_ignored"]:
        print("A different process value was ignored; the project .env wins.")
    if diagnostics["quoted_in_dotenv"]:
        print("The .env value is quoted; python-dotenv removes matching outer quotes.")
    if not diagnostics["classic_key_format"]:
        print(
            "The value does not match the legacy standard-key shape; current "
            "authorization-key formats may differ. The live API request is decisive."
        )

    try:
        get_api_key()
    except RuntimeError as exc:
        print(f"Credential validation: FAIL - {describe_error(exc)}")
        return False
    return True


__test__ = False


def test_embeddings():
    from rag.embedder import get_embedding_model

    vector = get_embedding_model().embed_query(
        "DocMind Gemini embedding connectivity check."
    )
    if not vector or not all(math.isfinite(float(value)) for value in vector):
        raise RuntimeError("Embedding API returned an empty or invalid vector.")
    print(f"Embedding API ({EMBEDDING_MODEL}): PASS; dimensions={len(vector)}")


test_embeddings.__test__ = False


def test_chat(model_name=MODEL_NAME):
    from rag.generator import get_llm

    response = get_llm(model_name).invoke(
        "This is a connectivity check. Reply with the single word OK."
    )
    content = response.content
    if isinstance(content, str):
        has_content = bool(content.strip())
    elif isinstance(content, list):
        has_content = bool(content)
    else:
        has_content = False
    if not has_content:
        raise RuntimeError("Chat API returned an empty response.")
    print(f"Chat API ({model_name}): PASS; response content received.")


test_chat.__test__ = False


def run_test(label, operation):
    try:
        operation()
        return True
    except Exception as exc:
        print(f"{label}: FAIL - {describe_error(exc)}")
        return False


def main():
    if not report_credential():
        return 1

    embedding_ok = run_test("Embedding API", test_embeddings)
    chat_models = [MODEL_NAME]
    if FALLBACK_MODEL and FALLBACK_MODEL != MODEL_NAME:
        chat_models.append(FALLBACK_MODEL)
    chat_results = [
        run_test(f"Chat API ({model})", lambda model=model: test_chat(model))
        for model in chat_models
    ]
    print(
        "Overall connectivity: "
        + ("PASS" if embedding_ok and all(chat_results) else "FAIL")
    )
    return 0 if embedding_ok and all(chat_results) else 1


if __name__ == "__main__":
    sys.exit(main())
