"""DocMind AI - Premium UI Styles and Components.

Provides design system CSS, SVG icons, and HTML component templates
inspired by ChatGPT, Claude, and Perplexity with Linear-grade craftsmanship.
"""

from html import escape


def get_custom_css() -> str:
    """Return custom CSS for a dark, minimalist, cinematic AI interface."""
    return """
    <style>
    /* Google Inter font */
    @import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700&family=JetBrains+Mono:wght@400;500&display=swap');

    :root {
        --bg-main: #0B0D13;
        --bg-surface: #12151E;
        --bg-surface-elevated: #181C28;
        --bg-surface-subtle: #1F2433;
        --border-subtle: rgba(255, 255, 255, 0.07);
        --border-focus: rgba(99, 102, 241, 0.4);
        --accent-primary: #3B82F6;
        --accent-glow: rgba(59, 130, 246, 0.15);
        --accent-emerald: #10B981;
        --accent-emerald-subtle: rgba(16, 185, 129, 0.12);
        --text-primary: #F1F5F9;
        --text-secondary: #94A3B8;
        --text-muted: #64748B;
        --radius-sm: 6px;
        --radius-md: 10px;
        --radius-lg: 14px;
        --radius-full: 9999px;
        --transition-fast: 0.15s cubic-bezier(0.4, 0, 0.2, 1);
        --transition-normal: 0.25s cubic-bezier(0.4, 0, 0.2, 1);
    }

    /* Streamlit Root Overrides */
    .stApp {
        background-color: var(--bg-main) !important;
        font-family: 'Plus Jakarta Sans', -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif !important;
        color: var(--text-primary) !important;
    }

    /* Hide standard Streamlit header decoration & footer */
    header[data-testid="stHeader"] {
        background: transparent !important;
        backdrop-filter: blur(12px) !important;
        -webkit-backdrop-filter: blur(12px) !important;
        border-bottom: 1px solid var(--border-subtle) !important;
    }
    footer {visibility: hidden !important;}
    #MainMenu {visibility: hidden !important;}

    /* Sidebar Styling */
    section[data-testid="stSidebar"] {
        background-color: var(--bg-surface) !important;
        border-right: 1px solid var(--border-subtle) !important;
        padding-top: 1rem !important;
    }

    section[data-testid="stSidebar"] .block-container {
        padding-top: 1.5rem !important;
        padding-left: 1.25rem !important;
        padding-right: 1.25rem !important;
    }

    /* Typography Defaults */
    h1, h2, h3, h4, h5, h6 {
        font-family: 'Plus Jakarta Sans', sans-serif !important;
        color: var(--text-primary) !important;
        font-weight: 600 !important;
        letter-spacing: -0.02em !important;
    }

    p, span, label {
        color: var(--text-secondary);
        font-size: 0.925rem;
        line-height: 1.6;
    }

    code, pre {
        font-family: 'JetBrains Mono', monospace !important;
    }

    /* Main Container layout */
    .main .block-container {
        max-width: 860px !important;
        padding-top: 2rem !important;
        padding-bottom: 7rem !important;
        margin: 0 auto !important;
    }

    /* Button Enhancements */
    div.stButton > button {
        border-radius: var(--radius-md) !important;
        font-family: 'Plus Jakarta Sans', sans-serif !important;
        font-weight: 500 !important;
        font-size: 0.875rem !important;
        transition: all var(--transition-fast) !important;
        border: 1px solid var(--border-subtle) !important;
        background-color: var(--bg-surface-elevated) !important;
        color: var(--text-primary) !important;
        padding: 0.5rem 1rem !important;
    }

    div.stButton > button:hover {
        border-color: var(--accent-primary) !important;
        background-color: var(--bg-surface-subtle) !important;
        color: #ffffff !important;
        box-shadow: 0 0 16px var(--accent-glow) !important;
        transform: translateY(-1px) !important;
    }

    div.stButton > button:active {
        transform: translateY(0px) !important;
    }

    /* Primary Accent Button */
    div.stButton > button[kind="primary"] {
        background: linear-gradient(135deg, #2563EB 0%, #1D4ED8 100%) !important;
        border: 1px solid rgba(255, 255, 255, 0.15) !important;
        color: #ffffff !important;
        box-shadow: 0 2px 10px rgba(37, 99, 235, 0.3) !important;
    }
    div.stButton > button[kind="primary"]:hover {
        background: linear-gradient(135deg, #3B82F6 0%, #2563EB 100%) !important;
        box-shadow: 0 4px 18px rgba(59, 130, 246, 0.45) !important;
    }

    /* Chat Messages Styling */
    div[data-testid="stChatMessage"] {
        background: transparent !important;
        border: none !important;
        padding: 1.25rem 0.5rem !important;
        margin-bottom: 0.5rem !important;
        animation: fadeInMessage 0.25s ease-out forwards;
    }

    @keyframes fadeInMessage {
        from { opacity: 0; transform: translateY(6px); }
        to { opacity: 1; transform: translateY(0); }
    }

    /* User Message Bubble */
    div[data-testid="stChatMessage"]:has(div[data-testid="stChatMessageAvatarUser"]) {
        background-color: rgba(30, 36, 51, 0.45) !important;
        border-radius: var(--radius-lg) !important;
        border: 1px solid var(--border-subtle) !important;
        padding: 1rem 1.25rem !important;
    }

    /* Assistant Message */
    div[data-testid="stChatMessage"]:has(div[data-testid="stChatMessageAvatarAssistant"]) {
        border-left: 2px solid rgba(59, 130, 246, 0.35) !important;
        padding-left: 1.25rem !important;
    }

    /* Chat Input Floating Container */
    div[data-testid="stChatInput"] {
        border-radius: var(--radius-lg) !important;
        background: var(--bg-surface-elevated) !important;
        border: 1px solid var(--border-subtle) !important;
        box-shadow: 0 8px 30px rgba(0, 0, 0, 0.45) !important;
        transition: border-color var(--transition-fast) !important;
    }

    div[data-testid="stChatInput"]:focus-within {
        border-color: var(--accent-primary) !important;
        box-shadow: 0 8px 30px rgba(0, 0, 0, 0.5), 0 0 15px var(--accent-glow) !important;
    }

    div[data-testid="stChatInput"] textarea {
        font-family: 'Plus Jakarta Sans', sans-serif !important;
        font-size: 0.95rem !important;
        color: var(--text-primary) !important;
    }

    div[data-testid="stChatInput"] textarea::placeholder {
        color: var(--text-muted) !important;
    }

    /* File Uploader Container */
    div[data-testid="stFileUploader"] {
        background-color: var(--bg-surface-elevated) !important;
        border: 1px dashed rgba(255, 255, 255, 0.12) !important;
        border-radius: var(--radius-md) !important;
        padding: 0.75rem !important;
        transition: border-color var(--transition-fast) !important;
    }

    div[data-testid="stFileUploader"]:hover {
        border-color: var(--accent-primary) !important;
    }

    div[data-testid="stFileUploader"] section {
        padding: 0.5rem !important;
    }

    /* Sliders */
    div[data-testid="stSlider"] label {
        font-weight: 500 !important;
        font-size: 0.8rem !important;
        color: var(--text-secondary) !important;
    }

    /* Expanders */
    div[data-testid="stExpander"] {
        border: 1px solid var(--border-subtle) !important;
        border-radius: var(--radius-md) !important;
        background-color: var(--bg-surface) !important;
        margin-top: 0.5rem !important;
    }

    div[data-testid="stExpander"] summary {
        font-weight: 500 !important;
        font-size: 0.85rem !important;
        color: var(--text-secondary) !important;
        padding: 0.5rem 0.75rem !important;
    }

    div[data-testid="stExpander"] summary:hover {
        color: var(--text-primary) !important;
    }

    /* DocMind Brand Logo Header in Sidebar */
    .docmind-brand {
        display: flex;
        align-items: center;
        gap: 10px;
        padding: 0.5rem 0 1rem 0;
        border-bottom: 1px solid var(--border-subtle);
        margin-bottom: 1.25rem;
    }

    .docmind-brand-icon {
        width: 32px;
        height: 32px;
        background: linear-gradient(135deg, #3B82F6 0%, #1D4ED8 100%);
        border-radius: 8px;
        display: flex;
        align-items: center;
        justify-content: center;
        box-shadow: 0 2px 10px rgba(59, 130, 246, 0.35);
    }

    .docmind-brand-title {
        font-size: 1.15rem;
        font-weight: 700;
        letter-spacing: -0.03em;
        color: #FFFFFF;
        margin: 0;
        line-height: 1.2;
    }

    .docmind-brand-badge {
        font-size: 0.65rem;
        font-weight: 600;
        text-transform: uppercase;
        letter-spacing: 0.05em;
        background: rgba(59, 130, 246, 0.15);
        color: #60A5FA;
        padding: 1px 6px;
        border-radius: 4px;
        border: 1px solid rgba(59, 130, 246, 0.25);
    }

    /* Status Pill / Badge */
    .status-card {
        background: var(--bg-surface-elevated);
        border: 1px solid var(--border-subtle);
        border-radius: var(--radius-md);
        padding: 0.85rem;
        margin-bottom: 1.25rem;
    }

    .status-card-header {
        display: flex;
        align-items: center;
        justify-content: space-between;
        margin-bottom: 0.5rem;
    }

    .status-pill {
        display: inline-flex;
        align-items: center;
        gap: 6px;
        font-size: 0.75rem;
        font-weight: 500;
        padding: 3px 8px;
        border-radius: var(--radius-full);
    }

    .status-pill.ready {
        background: var(--accent-emerald-subtle);
        color: #34D399;
        border: 1px solid rgba(16, 185, 129, 0.25);
    }

    .status-pill.empty {
        background: rgba(148, 163, 184, 0.1);
        color: var(--text-muted);
        border: 1px solid rgba(148, 163, 184, 0.2);
    }

    .status-pill.error {
        background: rgba(239, 68, 68, 0.12);
        color: #FCA5A5;
        border: 1px solid rgba(239, 68, 68, 0.3);
    }

    .status-pill-dot {
        width: 6px;
        height: 6px;
        border-radius: 50%;
        background-color: currentColor;
    }

    .status-pill.ready .status-pill-dot {
        box-shadow: 0 0 6px #10B981;
        animation: pulseGlow 2s infinite ease-in-out;
    }

    @keyframes pulseGlow {
        0%, 100% { opacity: 1; transform: scale(1); }
        50% { opacity: 0.6; transform: scale(0.9); }
    }

    .stat-row {
        display: flex;
        justify-content: space-between;
        align-items: center;
        font-size: 0.775rem;
        padding: 3px 0;
        color: var(--text-secondary);
    }
    .stat-row strong {
        color: var(--text-primary);
        font-weight: 600;
        font-family: 'JetBrains Mono', monospace;
    }

    /* Document Item in Sidebar */
    .doc-item {
        display: flex;
        align-items: center;
        justify-content: space-between;
        padding: 0.5rem 0.65rem;
        background: var(--bg-surface-elevated);
        border: 1px solid var(--border-subtle);
        border-radius: var(--radius-sm);
        margin-bottom: 0.4rem;
        transition: border-color var(--transition-fast);
    }

    .doc-item:hover {
        border-color: rgba(255, 255, 255, 0.15);
    }

    .doc-item-left {
        display: flex;
        align-items: center;
        gap: 8px;
        overflow: hidden;
    }

    .doc-item-title {
        font-size: 0.8rem;
        font-weight: 500;
        color: var(--text-primary);
        white-space: nowrap;
        overflow: hidden;
        text-overflow: ellipsis;
        max-width: 170px;
    }

    .doc-item-size {
        font-size: 0.7rem;
        color: var(--text-muted);
        font-family: 'JetBrains Mono', monospace;
        margin-left: auto;
    }

    /* Welcome / Hero Banner */
    .hero-container {
        padding: 3rem 1rem 2rem 1rem;
        text-align: center;
        max-width: 680px;
        margin: 0 auto;
    }

    .hero-badge {
        display: inline-flex;
        align-items: center;
        gap: 6px;
        background: rgba(59, 130, 246, 0.08);
        border: 1px solid rgba(59, 130, 246, 0.2);
        color: #93C5FD;
        font-size: 0.775rem;
        font-weight: 600;
        letter-spacing: 0.03em;
        padding: 4px 12px;
        border-radius: var(--radius-full);
        margin-bottom: 1.25rem;
    }

    .hero-title {
        font-size: 2.25rem !important;
        font-weight: 700 !important;
        letter-spacing: -0.04em !important;
        color: #FFFFFF !important;
        margin-bottom: 0.75rem !important;
        line-height: 1.2 !important;
    }

    .hero-subtitle {
        font-size: 1.025rem;
        color: var(--text-secondary);
        line-height: 1.6;
        margin-bottom: 2.25rem;
    }

    /* Prompt Suggestion Cards Grid */
    .suggestion-header {
        font-size: 0.75rem;
        font-weight: 600;
        text-transform: uppercase;
        letter-spacing: 0.08em;
        color: var(--text-muted);
        margin-bottom: 1rem;
        text-align: left;
    }

    /* Citation Card Container */
    .citation-card {
        background: var(--bg-surface-elevated);
        border: 1px solid var(--border-subtle);
        border-radius: var(--radius-md);
        padding: 0.75rem 1rem;
        margin-top: 0.5rem;
        transition: all var(--transition-fast);
    }
    .citation-card:hover {
        border-color: rgba(59, 130, 246, 0.3);
    }

    .citation-header {
        display: flex;
        align-items: center;
        gap: 8px;
        font-size: 0.8rem;
        font-weight: 600;
        color: #93C5FD;
        margin-bottom: 0.35rem;
    }

    .citation-snippet {
        font-size: 0.8rem;
        color: var(--text-secondary);
        font-style: italic;
        line-height: 1.5;
        border-left: 2px solid rgba(255, 255, 255, 0.1);
        padding-left: 8px;
        margin-top: 0.25rem;
    }

    /* Tooltip & Subtle Section Dividers */
    .sidebar-section-title {
        font-size: 0.7rem;
        font-weight: 600;
        text-transform: uppercase;
        letter-spacing: 0.08em;
        color: var(--text-muted);
        margin-top: 1.25rem;
        margin-bottom: 0.5rem;
        display: flex;
        align-items: center;
        gap: 6px;
    }

    /* Micro Loading Animation */
    .docmind-spinner {
        display: inline-block;
        width: 16px;
        height: 16px;
        border: 2px solid rgba(255, 255, 255, 0.1);
        border-radius: 50%;
        border-top-color: var(--accent-primary);
        animation: spin 0.8s linear infinite;
        vertical-align: middle;
        margin-right: 6px;
    }

    @keyframes spin {
        to { transform: rotate(360deg); }
    }

    /* Hide horizontal scroll */
    body {
        overflow-x: hidden;
    }

    /* Responsive adjustments for tablet & mobile */
    @media (max-width: 768px) {
        .main .block-container {
            padding-top: 1rem !important;
            padding-left: 1rem !important;
            padding-right: 1rem !important;
            padding-bottom: 6rem !important;
        }
        .hero-container {
            padding: 1.5rem 0.5rem 1.25rem 0.5rem;
        }
        .hero-title {
            font-size: 1.65rem !important;
        }
        .hero-subtitle {
            font-size: 0.925rem;
        }
        .doc-item-title {
            max-width: 140px;
        }
    }
    </style>
    """


def render_brand() -> str:
    """Render the DocMind brand header for the sidebar."""
    return """
    <div class="docmind-brand">
        <div class="docmind-brand-icon">
            <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="#FFFFFF" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
                <path d="M12 2a4 4 0 0 1 4 4c0 .7-.2 1.4-.5 2H19a2 2 0 0 1 2 2v10a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V10a2 2 0 0 1 2-2h3.5c-.3-.6-.5-1.3-.5-2a4 4 0 0 1 4-4z"/>
                <path d="M9 13v3"/>
                <path d="M15 13v3"/>
            </svg>
        </div>
        <div style="flex: 1;">
            <div style="display: flex; align-items: center; gap: 6px;">
                <span class="docmind-brand-title">DocMind</span>
                <span class="docmind-brand-badge">AI</span>
            </div>
            <div style="font-size: 0.725rem; color: #64748B; margin-top: 1px;">Intelligent PDF RAG</div>
        </div>
    </div>
    """


def render_status_card(
    is_ready: bool,
    doc_count: int,
    chunk_count: int,
    model_name: str,
    has_error: bool = False,
) -> str:
    """Render the knowledge base status widget."""
    if has_error:
        status_class = "error"
        status_label = "Index Inspection Error"
    elif is_ready:
        status_class = "ready"
        status_label = "Knowledge Base Active"
    else:
        status_class = "empty"
        status_label = "No Index Loaded"

    doc_display = "—" if has_error else str(doc_count)
    chunk_display = "—" if (has_error or chunk_count <= 0) else str(chunk_count)

    return f"""
    <div class="status-card">
        <div class="status-card-header">
            <span style="font-size: 0.75rem; font-weight: 600; text-transform: uppercase; letter-spacing: 0.05em; color: #94A3B8;">Index Status</span>
            <span class="status-pill {status_class}">
                <span class="status-pill-dot"></span>
                {status_label}
            </span>
        </div>
        <div class="stat-row">
            <span>Documents</span>
            <strong>{doc_display}</strong>
        </div>
        <div class="stat-row">
            <span>Total Chunks</span>
            <strong>{chunk_display}</strong>
        </div>
        <div class="stat-row">
            <span>Gemini Model</span>
            <strong style="color: #60A5FA; font-size: 0.725rem;">{escape(model_name)}</strong>
        </div>
    </div>
    """


def render_doc_item(filename: str, size_str: str, is_indexed: bool = True) -> str:
    """Render a clean document badge for indexed or pending files."""
    escaped_name = escape(filename)
    escaped_size = escape(size_str)
    stroke_color = "#34D399" if is_indexed else "#93C5FD"
    return f"""
    <div class="doc-item">
        <div class="doc-item-left">
            <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="{stroke_color}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
                <path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/>
                <polyline points="14 2 14 8 20 8"/>
                <line x1="16" y1="13" x2="8" y2="13"/>
                <line x1="16" y1="17" x2="8" y2="17"/>
                <polyline points="10 9 9 9 8 9"/>
            </svg>
            <span class="doc-item-title" title="{escaped_name}">{escaped_name}</span>
        </div>
        <span class="doc-item-size">{escaped_size}</span>
    </div>
    """


def render_hero_screen() -> str:
    """Render the cinematic welcome screen."""
    return """
    <div class="hero-container">
        <div class="hero-badge">
            <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5">
                <path d="M12 2v4M12 18v4M4.93 4.93l2.83 2.83M16.24 16.24l2.83 2.83M2 12h4M18 12h4M4.93 19.07l2.83-2.83M16.24 7.76l2.83-2.83"/>
            </svg>
            Retrieval-Augmented Document Intelligence
        </div>
        <h1 class="hero-title">Your documents.<br/>One intelligent conversation.</h1>
        <p class="hero-subtitle">
            Upload your PDFs and ask complex questions. DocMind AI extracts context, verifies supporting evidence, and provides cited, trustworthy answers.
        </p>
    </div>
    """


def render_source_item(index: int, source_name: str, snippet: str = "") -> str:
    """Render an individual citation card."""
    escaped_source = escape(source_name)
    escaped_snippet = escape(snippet) if snippet else ""
    snippet_html = f'<div class="citation-snippet">"{escaped_snippet}"</div>' if escaped_snippet else ""

    return f"""
    <div class="citation-card">
        <div class="citation-header">
            <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="#60A5FA" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
                <path d="M4 19.5A2.5 2.5 0 0 1 6.5 17H20"/>
                <path d="M6.5 2H20v20H6.5A2.5 2.5 0 0 1 4 19.5v-15A2.5 2.5 0 0 1 6.5 2z"/>
            </svg>
            <span>[{index}] {escaped_source}</span>
        </div>
        {snippet_html}
    </div>
    """
