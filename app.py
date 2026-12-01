import subprocess
import sys
from pathlib import Path

import streamlit as st
from streamlit.runtime.scriptrunner import get_script_run_ctx

# Auto-launch with streamlit (preferring project .venv) if run directly via python app.py
if __name__ == "__main__" and get_script_run_ctx(suppress_warning=True) is None:
    _venv_python = Path(__file__).resolve().parent / ".venv" / "Scripts" / "python.exe"
    _launcher = str(_venv_python) if _venv_python.exists() else sys.executable
    raise SystemExit(
        subprocess.call(
            [
                _launcher,
                "-m",
                "streamlit",
                "run",
                str(Path(__file__).resolve()),
            ]
        )
    )

from rag.config import (
    BASE_DIR,
    FALLBACK_MODEL,
    MODEL_NAME,
    VECTOR_STORE_DIR,
    get_api_key,
    get_api_key_diagnostics,
)
from rag.utils import (
    find_citation_snippet,
    format_file_size,
    get_indexed_stats,
    safe_error_message,
    safe_reset_vector_store,
)
from rag.loader import load_multiple_pdfs
from rag.chunker import chunk_documents
from rag.embedder import build_vector_store, load_vector_store
from rag.retriever import retrieve_relevant_chunks
from rag.generator import generate_answer
from rag.ui_components import (
    get_custom_css,
    render_brand,
    render_status_card,
    render_doc_item,
    render_hero_screen,
    render_source_item,
)


# --- Page Configuration ---
st.set_page_config(
    page_title="DocMind AI — Document Intelligence",
    page_icon="🧠",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Inject custom Linear/Claude inspired styling
st.markdown(get_custom_css(), unsafe_allow_html=True)

# --- Session State Initialization ---
if "messages" not in st.session_state:
    st.session_state.messages = []

if "uploaded_doc_records" not in st.session_state:
    st.session_state.uploaded_doc_records = {}

if "queued_prompt" not in st.session_state:
    st.session_state.queued_prompt = None

if "confirm_reset_kb" not in st.session_state:
    st.session_state.confirm_reset_kb = False

if "uploader_key" not in st.session_state:
    st.session_state.uploader_key = 0

if "index_feedback" not in st.session_state:
    st.session_state.index_feedback = None

if "cfg_chunk_size" not in st.session_state:
    st.session_state.cfg_chunk_size = 1000

if "cfg_chunk_overlap" not in st.session_state:
    st.session_state.cfg_chunk_overlap = 200

if "cfg_top_k" not in st.session_state:
    st.session_state.cfg_top_k = 4

if "vector_store" not in st.session_state:
    try:
        st.session_state.vector_store = load_vector_store()
    except Exception as exc:
        msg = safe_error_message(exc)
        _venv_python = Path(__file__).resolve().parent / ".venv" / "Scripts" / "python.exe"
        if "faiss" in msg.lower() and _venv_python.exists() and Path(sys.executable).resolve() != _venv_python.resolve():
            st.error(
                f"Could not load the saved knowledge base: {msg}\n\n"
                "Detected global Python interpreter instead of the project `.venv`. "
                "Launch with: `.\\.venv\\Scripts\\python.exe -m streamlit run app.py`"
            )
        else:
            st.error(f"Could not load the saved knowledge base: {msg}")
        st.stop()


# --- SIDEBAR: Document Workspace & Controls ---
with st.sidebar:
    # 1. DocMind Brand Header
    st.markdown(render_brand(), unsafe_allow_html=True)

    # 2. Workspace Navigation / New Chat
    col_new_chat, col_clear_kb = st.columns([1, 1])
    with col_new_chat:
        if st.button("✨ New Chat", use_container_width=True):
            st.session_state.messages = []
            st.session_state.confirm_reset_kb = False
            st.rerun()
    with col_clear_kb:
        if st.button(
            "🗑️ Reset KB",
            use_container_width=True,
            disabled=(st.session_state.vector_store is None and not VECTOR_STORE_DIR.exists()),
            help="Reset and clear the current knowledge base",
        ):
            st.session_state.confirm_reset_kb = not st.session_state.confirm_reset_kb

    if st.session_state.confirm_reset_kb:
        st.warning("This will permanently delete the local FAISS index.")
        c_confirm, c_cancel = st.columns(2)
        with c_confirm:
            if st.button("Confirm Reset", type="primary", use_container_width=True):
                try:
                    removed = safe_reset_vector_store(VECTOR_STORE_DIR, BASE_DIR)
                    st.session_state.vector_store = None
                    st.session_state.uploaded_doc_records = {}
                    st.session_state.messages = []
                    st.session_state.confirm_reset_kb = False
                    st.session_state.uploader_key += 1
                    st.session_state.index_feedback = (
                        "info",
                        "Knowledge base reset successfully."
                        if removed
                        else "Knowledge base state cleared (no saved index directory existed).",
                    )
                    st.rerun()
                except Exception as exc:
                    st.error(f"Error resetting: {safe_error_message(exc)}")
        with c_cancel:
            if st.button("Cancel", use_container_width=True):
                st.session_state.confirm_reset_kb = False
                st.rerun()

    # 3. Knowledge Base Status Card
    doc_count, chunk_count, indexed_filenames, stats_error = get_indexed_stats(
        st.session_state.vector_store
    )
    st.markdown(
        render_status_card(
            is_ready=(st.session_state.vector_store is not None and stats_error is None),
            doc_count=doc_count,
            chunk_count=chunk_count,
            model_name=MODEL_NAME,
            has_error=(stats_error is not None),
        ),
        unsafe_allow_html=True,
    )
    if stats_error:
        st.warning(stats_error)

    if st.session_state.index_feedback:
        fb_level, fb_msg = st.session_state.index_feedback
        st.session_state.index_feedback = None
        if fb_level == "success":
            st.success(fb_msg)
        elif fb_level == "info":
            st.info(fb_msg)
        else:
            st.warning(fb_msg)

    # 4. Document Library Section
    st.markdown(
        '<div class="sidebar-section-title"><span>📚</span> Document Library</div>',
        unsafe_allow_html=True,
    )

    uploaded_files = st.file_uploader(
        "Upload PDFs to index",
        type=["pdf"],
        accept_multiple_files=True,
        key=f"pdf_uploader_{st.session_state.uploader_key}",
        help="Upload one or multiple PDF documents to build your searchable knowledge base.",
        label_visibility="collapsed",
    )

    pending_records = {}
    if uploaded_files:
        for f in uploaded_files:
            file_size = getattr(f, "size", None)
            if file_size is None:
                file_size = len(f.getvalue()) if hasattr(f, "getvalue") else 0
            fname = Path(f.name).name
            size_label = format_file_size(file_size)
            pending_records[fname] = size_label

    # Display indexed documents first, then any pending selections
    indexed_set = set(indexed_filenames)
    if indexed_filenames:
        for fname in indexed_filenames:
            fsize = st.session_state.uploaded_doc_records.get(fname, "Indexed")
            st.markdown(render_doc_item(fname, fsize, is_indexed=True), unsafe_allow_html=True)

    if pending_records:
        for fname in sorted(pending_records):
            label_prefix = "Queued" if fname in indexed_set else "Pending"
            st.markdown(
                render_doc_item(
                    fname,
                    f"{label_prefix} · {pending_records[fname]}",
                    is_indexed=False,
                ),
                unsafe_allow_html=True,
            )

    # Index Build Trigger Button
    if uploaded_files:
        if st.button("⚡ Index Documents", type="primary", use_container_width=True):
            try:
                # 1. API Key verification
                get_api_key()

                # Step progress tracking
                progress_placeholder = st.empty()
                progress_placeholder.info("🔄 Extracting text from documents...")

                docs = []
                batch_hashes = set()
                loaded_sizes = {}
                for uploaded_file in uploaded_files:
                    try:
                        loaded_docs = load_multiple_pdfs([uploaded_file])
                        file_hash = (
                            loaded_docs[0].metadata.get("file_hash")
                            if loaded_docs
                            else None
                        )
                        if file_hash and file_hash in batch_hashes:
                            st.info(
                                f"Skipped duplicate content: {Path(uploaded_file.name).name}"
                            )
                            continue
                        if file_hash:
                            batch_hashes.add(file_hash)
                        clean_name = Path(uploaded_file.name).name
                        if clean_name in pending_records:
                            loaded_sizes[clean_name] = pending_records[clean_name]
                        docs.extend(loaded_docs)
                    except Exception as exc:
                        st.warning(
                            f"Skipped {Path(uploaded_file.name).name}: "
                            f"{safe_error_message(exc)}"
                        )

                if not docs:
                    progress_placeholder.error("No readable text found in selected PDFs.")
                    st.stop()

                # 2. Text Chunking (safely clamp overlap < chunk_size)
                chunk_size_val = st.session_state.get("cfg_chunk_size", 1000)
                chunk_overlap_val = min(
                    st.session_state.get("cfg_chunk_overlap", 200),
                    max(0, chunk_size_val - 1),
                )

                progress_placeholder.info("✂️ Splitting into chunks...")
                chunks = chunk_documents(docs, chunk_size_val, chunk_overlap_val)

                if not chunks:
                    progress_placeholder.error("No valid text chunks generated.")
                    st.stop()

                prev_chunks = chunk_count if stats_error is None else 0

                # 3. Embeddings & Vector Store
                progress_placeholder.info("🧬 Generating embeddings & indexing into FAISS...")
                vector_store = build_vector_store(chunks)
                st.session_state.vector_store = vector_store
                st.session_state.uploaded_doc_records.update(loaded_sizes)
                st.session_state.uploader_key += 1

                _, new_chunks, _, _ = get_indexed_stats(vector_store)
                added_chunks = max(0, new_chunks - prev_chunks)
                if added_chunks > 0:
                    st.session_state.index_feedback = (
                        "success",
                        f"✅ Knowledge base updated (+{added_chunks} chunks indexed).",
                    )
                else:
                    st.session_state.index_feedback = (
                        "info",
                        "Selected documents are already indexed (0 new chunks added).",
                    )
                st.rerun()

            except Exception as exc:
                st.error(f"Could not build knowledge base: {safe_error_message(exc)}")

    # 5. Expandable Advanced Technical Settings
    with st.expander("⚙️ Advanced Retrieval Settings", expanded=False):
        chunk_size = st.slider(
            "Chunk Size",
            min_value=200,
            max_value=2000,
            step=100,
            key="cfg_chunk_size",
            help="Maximum characters per chunk for semantic splitting.",
        )
        max_overlap = min(500, chunk_size - 1)
        if st.session_state.cfg_chunk_overlap > max_overlap:
            st.session_state.cfg_chunk_overlap = max_overlap
        chunk_overlap = st.slider(
            "Chunk Overlap",
            min_value=0,
            max_value=max_overlap,
            step=50,
            key="cfg_chunk_overlap",
            help="Character overlap between consecutive chunks (always less than Chunk Size).",
        )
        top_k = st.slider(
            "Top-K Retrieval",
            min_value=1,
            max_value=10,
            key="cfg_top_k",
            help="Number of most relevant chunks retrieved for the Gemini LLM prompt.",
        )

        st.caption(f"**Primary Model:** `{MODEL_NAME}`")
        if FALLBACK_MODEL:
            st.caption(f"**Fallback Model:** `{FALLBACK_MODEL}`")

        # Diagnostics check without exposing API key
        diag = get_api_key_diagnostics()
        if diag.get("configured"):
            st.caption("🟢 API Key is securely configured.")
        else:
            st.caption("🔴 API Key missing in environment or `.env`.")


# --- MAIN CONVERSATION AREA ---

# Top-k value fallback
retrieval_k = st.session_state.get("cfg_top_k", 4)

# Handle welcome screen when there are no messages
if not st.session_state.messages:
    st.markdown(render_hero_screen(), unsafe_allow_html=True)

    # 4 Clickable suggested question prompts
    st.markdown('<div class="suggestion-header">Suggested Questions</div>', unsafe_allow_html=True)

    col1, col2 = st.columns(2)
    with col1:
        if st.button("📄 Summarize my uploaded documents", use_container_width=True):
            st.session_state.queued_prompt = (
                "Provide a comprehensive summary of the key topics in the uploaded documents."
            )
            st.rerun()
        if st.button("🔍 Find the most important concepts", use_container_width=True):
            st.session_state.queued_prompt = (
                "What are the most important concepts, frameworks, and methodologies discussed?"
            )
            st.rerun()

    with col2:
        if st.button("⚖️ Compare information across sections", use_container_width=True):
            st.session_state.queued_prompt = (
                "Compare the key themes, differences, and contrasting findings across the documents."
            )
            st.rerun()
        if st.button("💡 Explain a specific topic with citations", use_container_width=True):
            st.session_state.queued_prompt = (
                "Explain the central thesis and provide specific supporting citations and evidence."
            )
            st.rerun()

    if st.session_state.vector_store is None:
        st.markdown(
            """
            <div style="margin-top: 2rem; padding: 1rem; border-radius: 8px; background: rgba(59, 130, 246, 0.05); border: 1px solid rgba(59, 130, 246, 0.2); text-align: center;">
                <span style="color: #93C5FD; font-size: 0.85rem;">👈 <strong>Getting started:</strong> Upload your PDF documents in the left sidebar and click <em>Index Documents</em>.</span>
            </div>
            """,
            unsafe_allow_html=True,
        )

# Render conversation turns
for msg in st.session_state.messages:
    role = msg.get("role", "user")
    content = msg.get("content", "")
    sources = msg.get("sources", [])
    chunks_preview = msg.get("chunks_preview", [])

    with st.chat_message(role):
        st.markdown(content)

        # Dedicated sources presentation
        if role == "assistant" and sources:
            with st.expander(f"📚 Sources & Citations ({len(sources)})", expanded=False):
                for idx, src in enumerate(sources, 1):
                    snippet = find_citation_snippet(src, chunks_preview)
                    st.markdown(render_source_item(idx, src, snippet), unsafe_allow_html=True)


# --- BOTTOM MESSAGE COMPOSER ---

# Check if a suggested prompt was queued
active_input = None
if st.session_state.queued_prompt:
    active_input = st.session_state.queued_prompt
    st.session_state.queued_prompt = None

chat_prompt = st.chat_input("Ask anything about your documents...")

question_to_process = chat_prompt or active_input

if question_to_process:
    if st.session_state.vector_store is None:
        st.warning("Please upload documents and build the knowledge base in the sidebar first.")
    else:
        # 1. Append user question to session state
        st.session_state.messages.append({
            "role": "user",
            "content": question_to_process,
        })

        with st.chat_message("user"):
            st.markdown(question_to_process)

        # 2. Assistant response generation
        with st.chat_message("assistant"):
            try:
                with st.spinner("Searching knowledge base..."):
                    retrieved_chunks = retrieve_relevant_chunks(
                        question_to_process,
                        st.session_state.vector_store,
                        k=retrieval_k,
                    )

                with st.spinner("Generating grounded answer with Gemini..."):
                    result = generate_answer(question_to_process, retrieved_chunks)

                answer_text = result.get("answer", "")
                sources_list = result.get("sources", [])

                # Collect snippet metadata for rich citations
                chunk_previews = []
                for chunk in retrieved_chunks:
                    source_fname = chunk.metadata.get("source", "Unknown")
                    page_num = chunk.metadata.get("page")
                    citation_label = (
                        f"{source_fname} (page {page_num + 1})"
                        if page_num is not None
                        else source_fname
                    )
                    chunk_previews.append({
                        "source": source_fname,
                        "citation": citation_label,
                        "content": chunk.page_content.strip(),
                    })

                # Display answer Markdown
                st.markdown(answer_text)

                # Render sources
                if sources_list:
                    with st.expander(f"📚 Sources & Citations ({len(sources_list)})", expanded=True):
                        for idx, src in enumerate(sources_list, 1):
                            snippet = find_citation_snippet(src, chunk_previews)
                            st.markdown(render_source_item(idx, src, snippet), unsafe_allow_html=True)

                # Append assistant response to history
                st.session_state.messages.append({
                    "role": "assistant",
                    "content": answer_text,
                    "sources": sources_list,
                    "chunks_preview": chunk_previews,
                })

            except Exception as exc:
                st.error(f"Could not answer the question: {safe_error_message(exc)}")
