# DocMind AI — PDF Question-Answering Assistant

## 1. Project Introduction

DocMind AI is a local Retrieval-Augmented Generation (RAG) web application for asking natural-language questions across one or more uploaded PDF documents and receiving grounded answers with page-level source citations.

## 2. Problem Statement

Searching long technical or academic PDFs manually is slow, while general-purpose chatbots without document grounding can fabricate claims or omit verifiable references. DocMind AI addresses this by extracting text locally from user PDFs, indexing semantic chunks in a persistent FAISS vector database, retrieving relevant excerpts per query, and constraining Gemini responses to the retrieved context with explicit citations.

## 3. Main Features

- **Multi-PDF Upload & Validation:** Validates `.pdf` extensions, rejects empty or unextractable PDFs per file without aborting valid uploads, strips directory paths from filenames, and skips duplicate content using SHA-256 hashes.
- **Persistent Local FAISS Vector Store:** Stores L2-normalized embeddings in a model-specific directory (`vector_store/gemini-embedding-001/`) and reloads existing indexes automatically across restarts.
- **Grounded Retrieval & Source Citations:** Retrieves top-K chunks above a similarity threshold (`>= 0.2`), instructs Gemini to treat excerpts as untrusted reference text, and renders deduplicated `filename (page N)` citations with retrieved text previews.
- **Resilient Gemini API Handling:** Configures a primary/fallback generation pair (`gemini-3.8-flash` → `gemini-3.5-flash-lite`), bounded retries with exponential backoff and `Retry-After` support for `429/500/502/503`, immediate fallback on `504`, and immediate failure on authentication/invalid-request errors.
- **Interactive Streamlit Workspace:** Includes a collapsible document library sidebar, live index status diagnostics, two-step Knowledge Base reset confirmation, clickable suggested prompts, and expandable **Advanced Retrieval Settings** (`Chunk Size`, `Chunk Overlap`, `Top-K Retrieval`).

## 4. Technology Stack

| Layer | Technology / Package |
| :--- | :--- |
| Language | Python `3.13.5` |
| Web Interface | `streamlit` (`1.58.0`) |
| RAG Orchestration & Splitting | `langchain-community` (`0.4.2`), `langchain-text-splitters` (`1.1.2`) |
| Gemini Integration | `langchain-google-genai==4.2.6` |
| Vector Database | `faiss-cpu==1.16.0` |
| PDF Extraction | `pypdf` (`6.14.2`) via `PyPDFLoader` |
| Configuration & Testing | `python-dotenv>=1.0,<2`, `pytest` |

## 5. Architecture Overview

```text
PDF Upload ──▶ File Validation & SHA-256 Deduplication (rag/loader.py)
                    │
                    ▼
           Metadata-Preserving Recursive Chunking (rag/chunker.py)
                    │
                    ▼
           Gemini Embeddings & FAISS Persistence (rag/embedder.py)
                    │
                    ▼
User Query ─▶ Similarity Search & Score Filter (rag/retriever.py)
                    │
                    ▼
           Grounded Prompt + Retry/Fallback LLM (rag/generator.py)
                    │
                    ▼
           Markdown Answer + Deduplicated Citations (app.py / rag/ui_components.py)
```

## 6. Actual Folder Structure

```text
RAG_project/
├── .streamlit/
│   └── config.toml                # Streamlit dark theme and XSRF settings
├── data/
│   └── uploaded_pdfs/             # Local upload folder (gitignored)
├── rag/
│   ├── __init__.py
│   ├── chunker.py                 # RecursiveCharacterTextSplitter + bounds checks
│   ├── config.py                  # .env precedence, model config, key redaction
│   ├── embedder.py                # Gemini embeddings + FAISS save/load/dedup
│   ├── generator.py               # Grounded prompt, retry/fallback, citations
│   ├── loader.py                  # Multi-PDF validation, SHA-256 dedup, cleanup
│   ├── retriever.py               # Top-K similarity search + threshold filter
│   ├── ui_components.py           # Custom CSS, SVG icons, escaped HTML cards
│   └── utils.py                   # Error redaction, index stats, safe reset helpers
├── tests/
│   └── test_rag_pipeline.py       # Offline deterministic unit & pipeline tests
├── vector_store/
│   └── gemini-embedding-001/      # Local persisted FAISS index (index.faiss, index.pkl)
├── .env.example                   # Environment variable template (placeholders only)
├── .gitignore
├── app.py                         # Streamlit application entry point
├── CODE_OPTIMIZATION_AUDIT.md     # Prior read-only code & dependency audit
├── pytest.ini                     # Pytest testpaths and capture configuration
├── README.md
├── requirements.txt               # Application runtime dependencies
└── test_gemini_connection.py      # Standalone live Gemini connectivity script
```

## 7. Installation Instructions (Windows)

Ensure Python 3.13 (or compatible Python 3.11+) is installed, then open PowerShell in the project root:

```powershell
cd "C:\Users\Gopesh\Desktop\jagmeet\PROJECTS\RAG_project"
```

## 8. Virtual Environment Setup

Create and activate `.venv`:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

## 9. Dependency Installation

Install the runtime dependencies using the virtual environment's Python executable:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

To run the automated test suite on a fresh setup, also install `pytest`:

```powershell
.\.venv\Scripts\python.exe -m pip install pytest
```

> **Note on dependency warnings:** `langchain-community` (`0.4.2`) emits a deprecation warning because LangChain is sunsetting the community package. It is retained intentionally because both `PyPDFLoader` and `FAISS` depend on it cleanly with the existing saved index. `anyio` also emits a pytest-10 `CallSpec2` warning under `pytest 9.2.0`.

## 10. `.env` Configuration

Create `.env` from `.env.example` (never commit `.env`):

```powershell
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
```

Edit `.env` and add your Gemini API credential plus optional model overrides:

```ini
GEMINI_API_KEY=your_api_key_here
GOOGLE_API_KEY=

GEMINI_PRIMARY_MODEL=gemini-3.8-flash
GEMINI_FALLBACK_MODEL=gemini-3.5-flash-lite
GEMINI_EMBEDDING_MODEL=gemini-embedding-001
```

- Project `.env` takes precedence over process environment variables.
- Within either source, `GEMINI_API_KEY` takes precedence over `GOOGLE_API_KEY`.
- Surrounding whitespace and literal quote characters inside keys are rejected with a clear error message.

## 11. Application Startup Instructions

Start the Streamlit application on port `8501`:

```powershell
.\.venv\Scripts\python.exe -m streamlit run app.py
```

Open `http://localhost:8501` in your browser.

## 12. Automated Testing Instructions (Offline)

The unit and pipeline suite in `tests/test_rag_pipeline.py` uses deterministic local doubles and temporary directories so it runs offline without consuming Gemini quota (`test_gemini_connection.py` is excluded from pytest collection):

```powershell
.\.venv\Scripts\python.exe -m pytest -v
```

Compile-check all Python modules:

```powershell
.\.venv\Scripts\python.exe -m compileall -q app.py rag tests
```

## 13. Live Gemini Connectivity Testing Instructions

To verify live API connectivity against Google's servers (requires internet access and a valid API key in `.env`):

```powershell
.\.venv\Scripts\python.exe test_gemini_connection.py
```

This script tests `GEMINI_EMBEDDING_MODEL`, `GEMINI_PRIMARY_MODEL`, and `GEMINI_FALLBACK_MODEL` independently and prints metadata/status without printing the API key.

## 14. Troubleshooting

- **`Could not import faiss python package`:** Ensure commands use `.\.venv\Scripts\python.exe` and that `faiss-cpu==1.16.0` is installed in `.venv`.
- **`Gemini API key is missing` or `HTTP 401/403`:** Confirm `.env` exists in the project root with a valid `GEMINI_API_KEY` or `GOOGLE_API_KEY`, without spaces or literal quotes, and with Generative Language API access enabled.
- **`The persisted FAISS index ... is incomplete`:** Only one of `index.faiss` / `index.pkl` exists in `vector_store/<embedding_model>/`. Back up or reset the index via **Reset KB** and re-index your PDFs.
- **Model unavailability (`HTTP 400/404/503`):** Verify that `GEMINI_PRIMARY_MODEL`, `GEMINI_FALLBACK_MODEL`, and `GEMINI_EMBEDDING_MODEL` configured in `.env` are enabled for your Google AI Studio / Gemini API account.

## 15. Security Considerations

- **Credential Protection:** `.env` is excluded by `.gitignore`, `.env.example` contains placeholders only, and `rag/config.py` / `rag/utils.py` redact configured key values from error strings and avoid logging or rendering secrets in the UI.
- **Upload & Path Safety:** Uploaded filenames are normalized via `Path(name).name`, non-`.pdf` files are rejected, and Knowledge Base resets validate that the target directory resolves strictly inside `<project_root>/vector_store/`.
- **HTML & Prompt-Injection Defenses:** `rag/ui_components.py` escapes dynamic strings with `html.escape()`, and `rag/generator.py` instructs the model to treat document excerpts as untrusted reference text.
- **XSRF Protection:** `enableXsrfProtection = true` is configured in `.streamlit/config.toml`.
- **FAISS Pickle Deserialization Warning:** `FAISS.load_local` in `rag/embedder.py` sets `allow_dangerous_deserialization=True` because LangChain's FAISS persistence stores metadata in `index.pkl`. Pickle deserialization is **not safe for untrusted or externally supplied files**; only load index files generated locally by this application.

## 16. Known Limitations

- **Academic / Prototype Scope:** Designed for single-user local execution and university evaluation; not hardened for multi-tenant production deployment.
- **No OCR Support:** Scanned or image-only PDFs without embedded selectable text cannot be parsed by `PyPDFLoader` and are rejected.
- **Single-User Concurrency:** `build_vector_store` does not implement file locking across simultaneous browser sessions.
- **No Response Streaming:** Answers are rendered after full generation so retry/fallback logic and citation extraction complete cleanly before display.
- **Model Availability Dependence:** Configured Gemini model IDs (`gemini-3.8-flash`, `gemini-3.5-flash-lite`, `gemini-embedding-001`) depend on external Google API availability and account entitlement.

## 17. Future Enhancements

- Add optional OCR fallback (e.g., Tesseract) for scanned PDFs.
- Migrate `FAISS` and PDF loading away from `langchain-community` once a verified standalone replacement and safe serialization format are validated.
- Add file locking or per-workspace namespaces for multi-session safety.
- Support selective single-document removal and conversation export.
