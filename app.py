"""
AutoCase AI — Professional Test Suite Generator
Powered by 15+ LLM Models (Gemini, Groq, OpenAI, Mistral, Cohere)
"""

import json
import time
import streamlit as st
import plotly.express as px
import plotly.graph_objects as go
import pandas as pd

from ai_client import AIClient, AVAILABLE_MODELS, get_key_link, get_provider_name, is_free_model
from prompt_engine import (build_test_case_prompt, build_analysis_prompt,
                           build_refinement_prompt, build_plain_to_story_prompt,
                           build_multi_story_prompt, build_gherkin_conversion_prompt,
                           build_automation_analysis_prompt, build_automation_java_prompt,
                           build_automation_basetest_prompt)
from parser import smart_parse, get_statistics, get_type_column
from exporter import to_excel, to_csv, to_json, to_markdown, to_jira_csv, to_testrail_csv, to_java_file

# ─────────────────────────────────────────────────────────────────────────────
# PAGE CONFIG
# ─────────────────────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="AutoCase AI — Test Suite Generator",
    page_icon="🧪",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ─────────────────────────────────────────────────────────────────────────────
# CUSTOM CSS
# ─────────────────────────────────────────────────────────────────────────────
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=JetBrains+Mono:wght@400;600&family=Sora:wght@300;400;600;700&display=swap');

html, body, [class*="css"] {
    font-family: 'Sora', sans-serif;
}

/* Dark gradient background */
.stApp {
    background: linear-gradient(135deg, #0f0c29, #302b63, #24243e);
    color: #E8E8F0;
}

/* Sidebar */
[data-testid="stSidebar"] {
    background: rgba(15, 12, 41, 0.95);
    border-right: 1px solid rgba(255,255,255,0.08);
}

/* Cards */
.metric-card {
    background: rgba(255,255,255,0.05);
    border: 1px solid rgba(255,255,255,0.1);
    border-radius: 16px;
    padding: 20px;
    text-align: center;
    backdrop-filter: blur(10px);
    transition: transform 0.2s;
}
.metric-card:hover { transform: translateY(-2px); }
.metric-card h2 { font-size: 2.5rem; font-weight: 700; margin: 0; }
.metric-card p  { font-size: 0.85rem; opacity: 0.7; margin: 0; text-transform: uppercase; letter-spacing: 1px; }

/* Badges */
.badge {
    display: inline-block;
    padding: 3px 10px;
    border-radius: 20px;
    font-size: 0.75rem;
    font-weight: 600;
    margin: 2px;
}
.badge-positive   { background: #1a4731; color: #4ade80; border: 1px solid #4ade80; }
.badge-negative   { background: #4a1a1a; color: #f87171; border: 1px solid #f87171; }
.badge-boundary   { background: #4a3a1a; color: #fbbf24; border: 1px solid #fbbf24; }
.badge-edge       { background: #1a3a4a; color: #38bdf8; border: 1px solid #38bdf8; }
.badge-regression { background: #3a1a4a; color: #c084fc; border: 1px solid #c084fc; }

/* ─────────────────────────────────────────────────────────────────────────
   FIX #1 — Uniform button height (fixes Gherkin Active size mismatch)
   All buttons share the same height/padding. Primary keeps gradient.
   Disabled buttons use a faded gradient — same visual family but dimmed.
───────────────────────────────────────────────────────────────────────── */
.stButton > button {
    background: rgba(255,255,255,0.06) !important;
    color: #E8E8F0 !important;
    border: 1px solid rgba(255,255,255,0.15) !important;
    border-radius: 10px !important;
    font-family: 'Sora', sans-serif !important;
    font-weight: 600 !important;
    padding: 0.5rem 1rem !important;
    height: 2.75rem !important;
    min-height: 2.75rem !important;
    max-height: 2.75rem !important;
    line-height: 1 !important;
    transition: all 0.2s !important;
    width: 100% !important;
    white-space: nowrap !important;
    overflow: hidden !important;
    text-overflow: ellipsis !important;
}
.stButton > button:hover {
    background: rgba(255,255,255,0.12) !important;
    border-color: rgba(255,255,255,0.3) !important;
    transform: translateY(-1px) !important;
}
.stButton > button[kind="primary"] {
    background: linear-gradient(135deg, #667eea, #764ba2) !important;
    border: none !important;
    box-shadow: 0 4px 15px rgba(102, 126, 234, 0.3) !important;
}
.stButton > button[kind="primary"]:hover {
    box-shadow: 0 8px 25px rgba(102, 126, 234, 0.5) !important;
    transform: translateY(-1px) !important;
}
/* Disabled = Gherkin Active, Apply (when no ref), etc. */
.stButton > button:disabled,
.stButton > button[disabled] {
    background: linear-gradient(135deg, #667eea44, #764ba244) !important;
    border: 1px solid rgba(102,126,234,0.35) !important;
    color: rgba(255,255,255,0.6) !important;
    cursor: default !important;
    height: 2.75rem !important;
    transform: none !important;
}

/* Input boxes */
.stTextArea textarea, .stTextInput input {
    background: rgba(255,255,255,0.05) !important;
    border: 1px solid rgba(255,255,255,0.15) !important;
    border-radius: 10px !important;
    color: #E8E8F0 !important;
    font-family: 'JetBrains Mono', monospace !important;
    font-size: 0.85rem !important;
}

/* Tabs */
.stTabs [data-baseweb="tab"] {
    background: transparent;
    border-radius: 8px;
    font-weight: 600;
    color: rgba(255,255,255,0.6);
}
.stTabs [aria-selected="true"] {
    background: rgba(102, 126, 234, 0.2);
    color: #667eea;
}

/* Header */
.main-header {
    text-align: center;
    padding: 2rem 0 1rem;
}
.main-header h1 {
    font-size: 2.8rem;
    font-weight: 700;
    background: linear-gradient(135deg, #667eea, #f093fb);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    margin-bottom: 0.3rem;
}
.main-header p {
    color: rgba(255,255,255,0.5);
    font-size: 1rem;
}

/* Risk badges */
.risk-high   { color: #f87171; font-weight: 700; }
.risk-medium { color: #fbbf24; font-weight: 700; }
.risk-low    { color: #4ade80; font-weight: 700; }

/* Table */
.stDataFrame { border-radius: 12px; overflow: hidden; }

/* Success/info box */
.stSuccess, .stInfo { border-radius: 10px; }

/* Divider */
hr { border-color: rgba(255,255,255,0.08); }

/* ─────────────────────────────────────────────────────────────────────────
   FIX #2 — Step Indicator (Paste Story → Analyze → Generate)
───────────────────────────────────────────────────────────────────────── */
.step-indicator {
    display: flex;
    align-items: center;
    gap: 0;
    background: rgba(255,255,255,0.03);
    border: 1px solid rgba(255,255,255,0.08);
    border-radius: 14px;
    padding: 14px 20px;
    margin-bottom: 16px;
}
.step-item {
    display: flex;
    align-items: center;
    gap: 10px;
    flex: 1;
}
.step-circle {
    width: 32px;
    height: 32px;
    border-radius: 50%;
    display: flex;
    align-items: center;
    justify-content: center;
    font-weight: 700;
    font-size: 0.85rem;
    flex-shrink: 0;
}
.step-circle.done   { background: #1a4731; color: #4ade80; border: 2px solid #4ade80; }
.step-circle.active { background: rgba(102,126,234,0.2); color: #667eea; border: 2px solid #667eea; }
.step-circle.idle   { background: rgba(255,255,255,0.05); color: rgba(255,255,255,0.3); border: 2px solid rgba(255,255,255,0.1); }
.step-label { font-size: 0.82rem; font-weight: 600; }
.step-label.done   { color: #4ade80; }
.step-label.active { color: #667eea; }
.step-label.idle   { color: rgba(255,255,255,0.3); }
.step-sublabel { font-size: 0.7rem; opacity: 0.6; margin-top: 1px; }
.step-arrow { color: rgba(255,255,255,0.2); font-size: 1.1rem; padding: 0 8px; flex-shrink: 0; }

/* Nudge banners */
.nudge-analyze {
    background: linear-gradient(135deg, rgba(251,191,36,0.12), rgba(251,191,36,0.06));
    border: 1px solid rgba(251,191,36,0.35);
    border-radius: 12px;
    padding: 12px 16px;
    margin-bottom: 12px;
    display: flex;
    align-items: center;
    gap: 10px;
    font-size: 0.87rem;
}
.nudge-done {
    background: linear-gradient(135deg, rgba(74,222,128,0.1), rgba(74,222,128,0.05));
    border: 1px solid rgba(74,222,128,0.3);
    border-radius: 12px;
    padding: 12px 16px;
    margin-bottom: 12px;
    display: flex;
    align-items: center;
    gap: 10px;
    font-size: 0.87rem;
}
</style>
""", unsafe_allow_html=True)

# ─────────────────────────────────────────────────────────────────────────────
# EXAMPLE STORIES
# ─────────────────────────────────────────────────────────────────────────────
EXAMPLE_STORIES = {
    "— Select an Example —": "",

    "🔐 User Login (Simple)": """Background:
Web application where users can register and log in using email and password.
The app supports both desktop and mobile browsers.

User Story:
As a registered user, I want to log in to the application using my email and password
so that I can access my personal dashboard securely.

Acceptance Criteria:
AC1: User can log in with a valid registered email and correct password
AC2: Login fails with a clear error message for wrong password (max 3 attempts before lockout)
AC3: Account is locked for 15 minutes after 3 consecutive failed attempts
AC4: "Forgot Password" link sends a reset email within 2 minutes
AC5: Session expires after 30 minutes of inactivity
AC6: Password field masks characters; show/hide toggle available

Additional Notes:
- Passwords must be minimum 8 characters with at least 1 number and 1 special character
- Login page must load within 2 seconds""",

    "💳 Payment Processing (Complex)": """Background:
E-commerce mobile app (Android & iOS) where registered users can browse products,
add to cart, and complete purchases using UPI, Credit/Debit Cards,
Net Banking, and Wallets (Paytm, PhonePe, Google Pay).

User Story:
As a registered customer, I want to make a payment for my cart items
using multiple payment methods so that I can complete my purchase quickly and securely.

Acceptance Criteria:
AC1: User can select from UPI, Credit/Debit Card, Net Banking, or Wallet
AC2: UPI payment must complete within 60 seconds or auto-cancel with refund
AC3: Card details are saved securely (PCI-DSS compliant); CVV never stored
AC4: Order summary shows itemized breakdown before final payment confirmation
AC5: Payment success/failure screen appears within 5 seconds of transaction
AC6: Failed payment automatically retries once; second failure shows error with reason

Additional Notes:
- Support for international cards (Visa/Mastercard)
- Minimum order value: ₹1, Maximum: ₹1,00,000 per transaction""",

    "🔍 Product Search & Filter": """Background:
E-commerce web platform with 50,000+ products across multiple categories.
Users can be guests or logged-in customers.

User Story:
As a shopper, I want to search and filter products
so that I can quickly find the items I want to buy.

Acceptance Criteria:
AC1: Search returns results within 2 seconds for any keyword query
AC2: Filters available: Price range, Brand, Rating (1-5 stars), Availability (In Stock)
AC3: Search handles typos and returns suggestions (e.g. "iphon" → iPhone results)
AC4: No results state shows friendly message and suggests related categories
AC5: Search results can be sorted by: Relevance, Price (Low-High/High-Low), Newest, Rating
AC6: Applied filters are shown as removable tags at the top of results

Additional Notes:
- Search must work on mobile (responsive design)
- Voice search support on mobile browsers""",
}

# ─────────────────────────────────────────────────────────────────────────────
# SESSION STATE
# ─────────────────────────────────────────────────────────────────────────────
if "history" not in st.session_state:
    st.session_state.history = []
if "current_df" not in st.session_state:
    st.session_state.current_df = None
if "current_raw" not in st.session_state:
    st.session_state.current_raw = ""
if "analysis" not in st.session_state:
    st.session_state.analysis = {}
if "api_validated" not in st.session_state:
    st.session_state.api_validated = False
if "current_story" not in st.session_state:
    st.session_state.current_story = ""
if "ref_format_applied" not in st.session_state:
    st.session_state.ref_format_applied = False
if "ref_clear_count" not in st.session_state:
    st.session_state.ref_clear_count = 0
if "converted_story" not in st.session_state:
    st.session_state.converted_story = ""
if "plain_english_input" not in st.session_state:
    st.session_state.plain_english_input = ""
if "multi_stories" not in st.session_state:
    st.session_state.multi_stories = []
if "automation_result" not in st.session_state:
    st.session_state.automation_result = None
if "basetest_code" not in st.session_state:
    st.session_state.basetest_code = ""
# FIX #2 — analysis_done tracks step 2 completion
if "analysis_done" not in st.session_state:
    st.session_state.analysis_done = False
# FIX #3 (Gherkin conversion) — persist format context from generation time
if "last_use_ref" not in st.session_state:
    st.session_state.last_use_ref = False
if "last_output_format" not in st.session_state:
    st.session_state.last_output_format = "Markdown Table"

# ─────────────────────────────────────────────────────────────────────────────
# HELPERS
# ─────────────────────────────────────────────────────────────────────────────
def get_client() -> AIClient | None:
    key = st.session_state.get("api_key", "").strip()
    model_display = st.session_state.get("selected_model", list(AVAILABLE_MODELS.keys())[0])
    if not key:
        return None
    return AIClient(api_key=key, model_display_name=model_display)


def color_type_row(val):
    val_upper = str(val).upper()
    colors = {
        "POSITIVE":    "background-color: #1a4731; color: #4ade80",
        "NEGATIVE":    "background-color: #4a1a1a; color: #f87171",
        "BOUNDARY":    "background-color: #4a3a1a; color: #fbbf24",
        "EDGE":        "background-color: #1a3a4a; color: #38bdf8",
        "REGRESSION":  "background-color: #3a1a4a; color: #c084fc",
        "PERFORMANCE": "background-color: #1a2a4a; color: #60a5fa",
        "SECURITY":    "background-color: #3a1a1a; color: #f43f5e",
    }
    for key, style in colors.items():
        if key in val_upper:
            return style
    return ""


def render_step_indicator(story_filled: bool, analysis_done: bool, generated: bool):
    """Render the 3-step progress bar above the Generate button."""
    s1_cls = "done" if story_filled else "active"
    s1_ico = "✓" if story_filled else "1"

    s2_cls = "done" if analysis_done else ("active" if story_filled else "idle")
    s2_ico = "✓" if analysis_done else "2"

    s3_cls = "done" if generated else ("active" if analysis_done else "idle")
    s3_ico = "✓" if generated else "3"

    st.markdown(f"""
<div class="step-indicator">
  <div class="step-item">
    <div class="step-circle {s1_cls}">{s1_ico}</div>
    <div>
      <div class="step-label {s1_cls}">Paste Story</div>
      <div class="step-sublabel">Add your user story</div>
    </div>
  </div>
  <div class="step-arrow">→</div>
  <div class="step-item">
    <div class="step-circle {s2_cls}">{s2_ico}</div>
    <div>
      <div class="step-label {s2_cls}">Analyze Story</div>
      <div class="step-sublabel">Understand risks & scope</div>
    </div>
  </div>
  <div class="step-arrow">→</div>
  <div class="step-item">
    <div class="step-circle {s3_cls}">{s3_ico}</div>
    <div>
      <div class="step-label {s3_cls}">Generate TCs</div>
      <div class="step-sublabel">Create full test suite</div>
    </div>
  </div>
</div>
""", unsafe_allow_html=True)


def _do_gherkin_conversion(df: pd.DataFrame) -> pd.DataFrame | None:
    """
    FIX #3 — Convert test steps to Gherkin format.

    Root cause of the blank-table bug:
    - Original code hardcoded use_reference=False in smart_parse after conversion.
    - When reference format was active at generation time, the AI output custom columns
      (e.g. TestCaseId | TestCaseName | Steps | Outcome) that don't match default columns.
    - Parsing with use_reference=False enforces default columns → everything becomes "—".

    Fix: read last_use_ref (saved at generation time) so we parse the Gherkin
    output with the same column mode that generated the original table.
    A fallback retry with the opposite mode handles edge cases.
    """
    client = get_client()
    if client is None:
        return None

    saved_use_ref    = st.session_state.get("last_use_ref", False)
    saved_out_format = st.session_state.get("last_output_format", "Markdown Table")

    g_raw = client.generate(build_gherkin_conversion_prompt(to_markdown(df)))

    # Parse with the same reference mode that was active at generation time
    g_df = smart_parse(g_raw, saved_out_format, use_reference=saved_use_ref)

    # Safety fallback: if result is empty or has too few columns, try opposite mode
    if g_df.empty or len(g_df.columns) < 3:
        g_df = smart_parse(g_raw, "Markdown Table", use_reference=not saved_use_ref)

    return g_df if not g_df.empty else None


# ─────────────────────────────────────────────────────────────────────────────
# SIDEBAR
# ─────────────────────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown("## ⚙️ Configuration")
    st.divider()

    # API Key hint updates based on selected model
    selected_for_hint = st.session_state.get("selected_model", "")
    provider_for_hint = get_provider_name(selected_for_hint) if selected_for_hint else "gemini"
    provider_hint_map = {
        "gemini":  "AIzaSy... (Google Gemini)",
        "groq":    "gsk_... (Groq)",
        "openai":  "sk-... (OpenAI)",
        "mistral": "... (Mistral AI)",
        "cohere":  "... (Cohere)",
    }
    key_placeholder = provider_hint_map.get(provider_for_hint, "Paste your API key here...")

    api_key = st.text_input(
        "🔑 AI Provider API Key",
        type="password",
        placeholder=key_placeholder,
        help="Each AI provider has its own key. Select a model first, then click the key link below.",
        key="api_key",
    )

    if api_key:
        if st.button("✅ Validate Key"):
            with st.spinner("Validating..."):
                client = get_client()
                if client and client.validate_key():
                    st.session_state.api_validated = True
                    st.success("API Key valid!")
                else:
                    st.session_state.api_validated = False
                    st.error("Invalid API Key")
        if st.session_state.api_validated:
            st.markdown("🟢 **Connected**")
    else:
        st.markdown("🔴 **Not Connected**")
        st.caption("[Get Free API Key →](https://aistudio.google.com/app/apikey)")

    st.divider()
    st.markdown("## 🤖 Model")
    selected_model = st.selectbox("Model", list(AVAILABLE_MODELS.keys()), key="selected_model")

    if selected_model:
        provider = get_provider_name(selected_model)
        key_link = get_key_link(selected_model)
        free_badge = "🟢 Free" if is_free_model(selected_model) else "🔴 Paid"
        provider_labels = {
            "gemini":  "Google Gemini",
            "groq":    "Groq",
            "openai":  "OpenAI",
            "mistral": "Mistral AI",
            "cohere":  "Cohere",
        }
        st.caption(f"**Provider:** {provider_labels.get(provider, provider)}  |  {free_badge}")
        if key_link:
            st.caption(f"[🔑 Get API Key for this model →]({key_link})")

    st.divider()
    st.markdown("## 🎛️ Test Settings")

    tc_types = st.multiselect(
        "Test Case Types",
        ["POSITIVE", "NEGATIVE", "BOUNDARY", "EDGE", "REGRESSION", "PERFORMANCE", "SECURITY", "USABILITY"],
        default=["POSITIVE", "NEGATIVE", "BOUNDARY", "EDGE", "REGRESSION"],
        key="tc_types",
    )

    output_format = st.selectbox(
        "Output Format",
        ["Markdown Table", "JSON", "Numbered List"],
        key="output_format",
    )

    priority_filter = st.selectbox(
        "Priority Filter",
        ["All", "High", "Medium", "Low"],
        key="priority_filter",
    )

    tc_id_prefix = st.text_input("TC ID Prefix", value="TC", max_chars=10, key="tc_id_prefix")

    tc_count = st.slider(
        "🎯 Number of Test Cases",
        min_value=10, max_value=60, value=20, step=5,
        help="How many test cases to generate. More = slower but more thorough.",
        key="tc_count",
    )

    use_gherkin = st.toggle(
        "BDD / Gherkin Steps",
        value=False,
        help="Format all test steps as Given / When / Then. Great for teams using Cucumber or Behave.",
        key="use_gherkin",
    )

    st.divider()
    st.markdown("## 📚 Reference Examples")
    st.caption("Teach the AI your exact format by providing a sample")

    _rc = st.session_state.ref_clear_count
    ref_story = st.text_area("Sample User Story", height=100, key=f"ref_story_{_rc}",
                              placeholder="Paste a sample user story here...")
    ref_tc = st.text_area("Sample Test Cases", height=120, key=f"ref_tc_{_rc}",
                           placeholder="Paste sample test cases here...\nColumns: TestCase | Description | TestSteps | Outcome | TestStatus")

    has_reference = bool(ref_story.strip() and ref_tc.strip())

    col_apply, col_clear = st.columns(2, gap="small")

    if col_apply.button("✅ Apply", use_container_width=True, disabled=not has_reference,
                        help="Apply this reference format — AI will strictly follow your sample"):
        st.session_state.ref_format_applied = True
        st.success("✅ Format applied! AI will strictly follow your sample.")

    if col_clear.button("🗑️ Clear", use_container_width=True,
                        help="Clear reference examples and reset to auto format"):
        st.session_state.ref_format_applied = False
        st.session_state.ref_clear_count += 1
        st.rerun()

    if st.session_state.ref_format_applied and has_reference:
        st.markdown("🟢 **Custom format active** — AI will replicate your sample")
    else:
        st.markdown("🔵 **Auto mode** — AI will use its own optimized format")

    st.divider()
    st.markdown("## 📜 History")
    if st.session_state.history:
        for i, h in enumerate(reversed(st.session_state.history[-10:])):
            if st.button(f"📄 {h['title'][:28]}...", key=f"hist_{i}"):
                st.session_state.current_df    = h["df"]
                st.session_state.current_raw   = h["raw"]
                st.session_state.current_story = h["story"]
                # Restore format context so Gherkin conversion works correctly on history items
                st.session_state.last_use_ref      = h.get("use_ref", False)
                st.session_state.last_output_format = h.get("output_format", "Markdown Table")
        if st.button("🗑️ Clear History"):
            st.session_state.history = []
            st.rerun()
    else:
        st.caption("No history yet")


# ─────────────────────────────────────────────────────────────────────────────
# MAIN CONTENT
# ─────────────────────────────────────────────────────────────────────────────
st.markdown("""
<div class="main-header">
    <h1>⚡ AutoCase AI</h1>
    <p>Your AI QA Agent · Story to Test Suite in Seconds · 15+ Models · Free</p>
</div>
""", unsafe_allow_html=True)

tab1, tab2, tab3, tab4, tab5 = st.tabs(["🚀 Generate", "📊 Analytics", "📝 Editor", "🤖 Automation", "ℹ️ Help"])

# ════════════════════════════════════════════════════════════════════════════
# TAB 1 — GENERATE
# ════════════════════════════════════════════════════════════════════════════
with tab1:
    col_left, col_right = st.columns([1.2, 1], gap="large")

    with col_left:
        st.markdown("### 📄 User Story Input")

        # ── Input Mode ───────────────────────────────────────────────────────
        input_mode = st.radio(
            "Input Mode",
            ["✍️ Type / Paste", "📁 Upload .txt file", "💬 Plain English (No User Story?)", "📚 Multi-Story (Batch)"],
            horizontal=True,
        )

        user_story = ""

        # ── MODE 1: Type / Paste ─────────────────────────────────────────────
        if input_mode == "✍️ Type / Paste":

            selected_example = st.selectbox(
                "📂 Load an Example Story",
                options=list(EXAMPLE_STORIES.keys()),
                index=0,
                help="New to User Stories? Pick an example to see the format and try a live generation!",
                key="example_selector",
            )

            if selected_example != "— Select an Example —":
                new_val = EXAMPLE_STORIES[selected_example]
                if st.session_state.get("user_story_input") != new_val:
                    st.session_state["user_story_input"] = new_val
                    st.session_state.analysis_done = False  # reset step state on new story
                    st.rerun()

            user_story = st.text_area(
                "Paste your User Story (Background + Acceptance Criteria)",
                height=300,
                placeholder="""Background:
[Describe the system context]

User Story:
As a [role], I want to [goal] so that [benefit]

Acceptance Criteria:
AC1: [Testable criterion]
AC2: [Testable criterion]
...""",
                key="user_story_input",
            )

            # ── Format Quality Warning ───────────────────────────────────────
            if user_story.strip():
                has_story_keywords = any(kw in user_story.lower() for kw in [
                    "as a", "i want", "so that", "acceptance criteria", "background", "ac1", "ac2"
                ])
                if not has_story_keywords:
                    st.warning(
                        "⚠️ **Tip:** Your input doesn't look like a standard User Story format. "
                        "Test cases will still be generated, but adding **Background**, **User Story**, "
                        "and **Acceptance Criteria** sections will produce much better results. "
                        "Use the example loader above or switch to **Plain English** mode below.",
                        icon=None,
                    )
                elif selected_example == "— Select an Example —":
                    ac_count = sum(1 for line in user_story.split("\n") if line.strip().upper().startswith("AC"))
                    if ac_count == 0:
                        st.info("💡 **Tip:** Add numbered Acceptance Criteria (AC1, AC2...) for more targeted test cases.")

        # ── MODE 2: Upload .txt ──────────────────────────────────────────────
        elif input_mode == "📁 Upload .txt file":
            uploaded = st.file_uploader("Upload .txt file", type=["txt"])
            if uploaded:
                user_story = uploaded.read().decode("utf-8")
                st.text_area("File Content (Preview)", user_story, height=200, disabled=True)

        # ── MODE 3: Plain English ────────────────────────────────────────────
        elif input_mode == "💬 Plain English (No User Story?)":
            st.markdown("""
<div style="background: rgba(102,126,234,0.12); border: 1px solid rgba(102,126,234,0.3);
     border-radius: 12px; padding: 14px 16px; margin-bottom: 12px;">
    <b>💬 No User Story? No problem!</b><br>
    <span style="opacity:0.8; font-size:0.9rem;">
    Just describe the feature in plain English — what it does, who uses it, what should happen.
    The AI will convert it into a proper User Story first, then generate test cases from it.
    </span>
</div>
""", unsafe_allow_html=True)

            plain_input = st.text_area(
                "Describe the feature in your own words",
                height=180,
                placeholder="""Examples:
• "I'm building a login page where users enter email and password. Wrong password should show an error. After 3 wrong tries, lock the account."

• "A shopping cart where users add items, see total price, apply discount codes, and checkout."

• "A profile edit page where users can change name, photo, and email. Email needs to be verified after change."
""",
                key="plain_english_textarea",
            )

            convert_clicked = st.button(
                "✨ Convert to User Story",
                type="primary",
                use_container_width=True,
                disabled=not plain_input.strip(),
            )

            if convert_clicked and plain_input.strip():
                if not api_key:
                    st.error("🔑 Please add your API Key in the sidebar first!")
                else:
                    with st.spinner("✨ Converting to a proper User Story..."):
                        client = get_client()
                        convert_prompt = build_plain_to_story_prompt(plain_input)
                        converted = client.generate(convert_prompt)
                        st.session_state.converted_story = converted
                        st.session_state.plain_english_input = plain_input
                        st.session_state.analysis_done = False

            if st.session_state.converted_story:
                st.markdown("#### ✅ Converted User Story — Review & Edit if needed:")
                st.session_state.converted_story = st.text_area(
                    "Converted Story (editable)",
                    value=st.session_state.converted_story,
                    height=280,
                    key="converted_story_editor",
                )
                user_story = st.session_state.converted_story
                st.success("🎉 Story ready! Click **Analyze Story First** then **Generate Test Cases** below.")
                if st.button("🔄 Re-convert (different description)", use_container_width=False):
                    st.session_state.converted_story = ""
                    st.rerun()
            else:
                user_story = ""

        # ── MODE 4: Multi-Story ──────────────────────────────────────────────
        else:  # "📚 Multi-Story (Batch)"
            st.markdown("""
<div style="background: rgba(251,191,36,0.1); border: 1px solid rgba(251,191,36,0.3);
     border-radius: 12px; padding: 14px 16px; margin-bottom: 12px;">
    <b>📚 Batch Mode — Multiple User Stories</b><br>
    <span style="opacity:0.8; font-size:0.9rem;">
    Paste 2–5 user stories separated by <code>---</code> on its own line.
    Each story gets its own TC block with prefixed IDs (S1_001, S2_001…).
    </span>
</div>
""", unsafe_allow_html=True)

            multi_input = st.text_area(
                "Paste multiple User Stories (separated by ---)",
                height=320,
                placeholder="""User Story 1:
As a user, I want to log in with email and password...

Acceptance Criteria:
AC1: Valid credentials grant access
AC2: Invalid password shows error

---

User Story 2:
As a user, I want to reset my password via email...

Acceptance Criteria:
AC1: Reset link sent within 2 minutes
AC2: Link expires after 24 hours""",
                key="multi_story_input",
            )

            if multi_input.strip():
                stories_list = [s.strip() for s in multi_input.split("\n---\n") if s.strip()]
                if len(stories_list) == 1:
                    stories_list = [s.strip() for s in multi_input.split("---") if s.strip()]
                st.info(f"📚 **{len(stories_list)} stories detected** — will generate ~{tc_count} TCs per story ({len(stories_list) * tc_count} total)")
                st.session_state.multi_stories = stories_list
                user_story = multi_input
            else:
                st.session_state.multi_stories = []
                user_story = ""

        # ── Extra Instructions ───────────────────────────────────────────────
        extra_instructions = st.text_area(
            "💡 Extra Instructions (optional)",
            height=80,
            placeholder="e.g. Focus more on security cases, use Gherkin format for steps, test mobile views...",
            key="extra_instructions",
        )

        st.divider()

        # ── FIX #2: STEP INDICATOR ───────────────────────────────────────────
        story_filled   = bool(user_story.strip())
        analysis_done  = st.session_state.analysis_done
        generated_before = st.session_state.current_df is not None

        render_step_indicator(story_filled, analysis_done, generated_before)

        # ── FIX #2: ANALYZE NUDGE BANNER ────────────────────────────────────
        if story_filled and not analysis_done:
            st.markdown("""
<div class="nudge-analyze">
    <span style="font-size:1.3rem">💡</span>
    <div>
        <strong>Analyze your story first!</strong>
        <span style="opacity:0.8"> — Click <em>Analyze Story</em> on the right to detect risks, AC count,
        and key test areas. This helps the AI generate more accurate test cases.</span>
    </div>
</div>
""", unsafe_allow_html=True)
        elif story_filled and analysis_done:
            st.markdown("""
<div class="nudge-done">
    <span style="font-size:1.3rem">✅</span>
    <div>
        <strong>Story analyzed!</strong>
        <span style="opacity:0.8"> — Risks and test areas identified. You're ready to generate a targeted test suite.</span>
    </div>
</div>
""", unsafe_allow_html=True)

        # Show active format mode
        if st.session_state.ref_format_applied:
            st.markdown("🟢 **Custom reference format active** — output will match your sample")
        else:
            st.markdown("🔵 **Auto format mode** — AI will use optimized default format")

        col_btn1, col_btn2 = st.columns(2)
        generate_clicked = col_btn1.button("🚀 Generate Test Cases", type="primary", use_container_width=True)
        analyze_clicked  = col_btn2.button("🔍 Analyze Story", use_container_width=True)

    # ── RIGHT COLUMN: STORY ANALYSIS ─────────────────────────────────────────
    with col_right:
        st.markdown("### 📈 Story Analysis")

        if analyze_clicked and user_story:
            if not api_key:
                st.error("Please enter your API Key in the sidebar")
            else:
                with st.spinner("Analyzing story..."):
                    client = get_client()
                    prompt = build_analysis_prompt(user_story)
                    analysis = client.generate_json(prompt)
                    st.session_state.analysis = analysis
                    st.session_state.analysis_done = True  # FIX #2: mark step 2 complete

        analysis = st.session_state.analysis
        if analysis:
            risk = analysis.get("risk_level", "Medium")
            risk_class = {"High": "risk-high", "Medium": "risk-medium", "Low": "risk-low"}.get(risk, "risk-medium")

            # FIX #3 (prompt): multi-sentence summary covering all flows
            summary_text = analysis.get("story_summary", "—")
            st.markdown(f"""
            <div class="metric-card">
                <p>Story Summary</p>
                <p style="font-size:0.9rem; opacity:1; margin-top:8px; text-align:left; line-height:1.5">{summary_text}</p>
            </div>
            """, unsafe_allow_html=True)

            st.markdown("")  # spacer

            m1, m2, m3 = st.columns(3)
            m1.metric("AC Count", analysis.get("acceptance_criteria_count", "—"))
            m2.metric("Suggested TCs", analysis.get("suggested_tc_count", "—"))
            m3.markdown(f"**Risk Level**<br><span class='{risk_class}'>{risk}</span>", unsafe_allow_html=True)

            # FIX #3 (prompt): per-AC breakdown with individual risk coloring
            ac_map = analysis.get("ac_coverage_map", [])
            if ac_map:
                st.markdown("**📋 Acceptance Criteria Detected:**")
                for ac in ac_map:
                    ac_id   = ac.get("id", "AC?")
                    ac_desc = ac.get("description", "")
                    ac_risk = ac.get("risk", "")
                    risk_color = {"High": "#f87171", "Medium": "#fbbf24", "Low": "#4ade80"}.get(ac_risk, "#888")
                    st.markdown(
                        f'<div style="background:rgba(255,255,255,0.04); border-left: 3px solid {risk_color}; '
                        f'padding:6px 10px; border-radius:0 8px 8px 0; margin-bottom:5px; font-size:0.82rem;">'
                        f'<strong style="color:{risk_color}">{ac_id}</strong> — {ac_desc}</div>',
                        unsafe_allow_html=True
                    )

            if analysis.get("identified_risks"):
                st.markdown("**⚠️ Identified Risks:**")
                for r in analysis["identified_risks"]:
                    st.markdown(f"- {r}")

            if analysis.get("key_test_areas"):
                st.markdown("**🎯 Key Test Areas:**")
                cols = st.columns(2)
                for i, area in enumerate(analysis["key_test_areas"]):
                    cols[i % 2].markdown(f"✓ {area}")

            # FIX #3 (prompt): Additional Notes section now captured
            notes_items = analysis.get("additional_notes_coverage", [])
            if notes_items:
                st.markdown("**📎 Additional Notes / Constraints:**")
                for n in notes_items:
                    st.markdown(f"- {n}")

            flags = []
            if analysis.get("has_boundary_values"): flags.append("📏 Boundary Values")
            if analysis.get("has_roles"):           flags.append("👥 Role-Based")
            if analysis.get("has_integrations"):    flags.append("🔗 Integrations")
            if flags:
                st.markdown(" ".join([f"`{f}`" for f in flags]))

        else:
            st.info("Click **Analyze Story** to get AI insights before generating test cases.")
            st.markdown("""
            **What analysis gives you:**
            - Full breakdown of every Acceptance Criterion detected
            - Risk level per AC (not just overall)
            - Additional notes and constraints captured
            - Key test areas to focus on
            - Detected: boundary values, roles, integrations
            """)

    # ── GENERATION ──────────────────────────────────────────────────────────
    if generate_clicked:
        if not api_key:
            st.error("🔑 Please add your API Key in the sidebar first!")
        elif not user_story.strip():
            st.error("📄 Please paste a User Story above!")
        elif not tc_types:
            st.error("🎛️ Select at least one test case type in the sidebar!")
        else:
            st.divider()
            is_multi = input_mode == "📚 Multi-Story (Batch)" and len(st.session_state.multi_stories) > 1

            st.markdown("### 🤖 Generating Test Cases...")
            progress   = st.progress(0, "Building prompt...")
            status_text = st.empty()
            result_box  = st.empty()

            try:
                client  = get_client()
                use_ref = st.session_state.ref_format_applied and bool(ref_story.strip() and ref_tc.strip())

                # FIX #3 (Gherkin) — snapshot format context at generation time
                st.session_state.last_use_ref      = use_ref
                st.session_state.last_output_format = output_format

                # ── Build prompt ──────────────────────────────────────────────
                if is_multi:
                    prompt = build_multi_story_prompt(
                        stories=st.session_state.multi_stories,
                        tc_types=tc_types,
                        output_format=output_format,
                        tc_id_prefix=tc_id_prefix,
                        priority_filter=priority_filter,
                        tc_count_per_story=tc_count,
                        use_gherkin=use_gherkin,
                    )
                else:
                    prompt = build_test_case_prompt(
                        user_story=user_story,
                        tc_types=tc_types,
                        output_format=output_format,
                        ref_story=ref_story if use_ref else "",
                        ref_testcases=ref_tc if use_ref else "",
                        extra_instructions=extra_instructions,
                        tc_id_prefix=tc_id_prefix,
                        priority_filter=priority_filter,
                        tc_count=tc_count,
                        use_gherkin=use_gherkin,
                    )

                progress.progress(20, "Sending to AI model...")
                start = time.time()

                # Stream output with throttle (every 40 chars to reduce UI churn)
                raw_output = ""
                _chunk_buf = ""
                status_text.markdown("⏳ AI is thinking...")
                for chunk in client.stream_generate(prompt):
                    raw_output += chunk
                    _chunk_buf += chunk
                    if len(_chunk_buf) >= 40:
                        result_box.markdown(f"```\n{raw_output[-800:]}\n```")
                        _chunk_buf = ""
                result_box.markdown(f"```\n{raw_output[-800:]}\n```")  # final flush

                elapsed = round(time.time() - start, 1)
                progress.progress(70, "Parsing results...")

                df = smart_parse(raw_output, output_format, use_reference=use_ref)
                st.session_state.current_df    = df
                st.session_state.current_raw   = raw_output
                st.session_state.current_story = user_story
                result_box.empty()

                # Smart title extraction for history
                def _extract_title(story_text: str) -> str:
                    for line in story_text.split("\n"):
                        l = line.strip()
                        if l.lower().startswith("as a") or l.lower().startswith("user story:"):
                            clean = l.replace("User Story:", "").replace("user story:", "").strip()
                            return clean[:55] if clean else l[:55]
                    for line in story_text.split("\n"):
                        l = line.strip()
                        if l and l.lower() not in ("background:", "user story:", "acceptance criteria:"):
                            return l[:55]
                    return story_text.strip()[:55]

                story_title = _extract_title(user_story)
                st.session_state.history.append({
                    "title":     story_title,
                    "story":     user_story,
                    "df":        df,
                    "raw":       raw_output,
                    "timestamp": time.strftime("%H:%M"),
                    # FIX #3 (Gherkin) — save format context into history
                    "use_ref":      use_ref,
                    "output_format": output_format,
                })

                progress.progress(100, "Done!")
                status_text.empty()

                # ── RESULTS ──────────────────────────────────────────────────
                stats = get_statistics(df)
                total = stats.get("total", 0)

                st.success(f"✅ Generated **{total} test cases** in {elapsed}s")

                t1, t2, t3 = st.columns(3)
                t1.metric("📦 Total Test Cases", total)
                t2.metric("⏱️ Generation Time", f"{elapsed}s")
                is_custom = st.session_state.ref_format_applied and bool(ref_story.strip())
                with t3:
                    st.markdown("**📐 Format Mode**")
                    st.markdown("🟢 **Custom Format Active**" if is_custom else "🔵 **Auto Format**")

                st.divider()

                # Type metrics
                cm = st.columns(5)
                type_emojis = {"POSITIVE": "✅", "NEGATIVE": "❌", "BOUNDARY": "📏", "EDGE": "⚡", "REGRESSION": "🔁"}
                by_type = stats.get("by_type", {})
                for i, (tc_type, emoji) in enumerate(type_emojis.items()):
                    cm[i].metric(f"{emoji} {tc_type.title()}", by_type.get(tc_type, 0))

                st.divider()

                # Priority metrics
                by_priority = stats.get("by_priority", {})
                pc = st.columns(3)
                pc[0].metric("🔴 High Priority",   by_priority.get("High", 0))
                pc[1].metric("🟡 Medium Priority", by_priority.get("Medium", 0))
                pc[2].metric("🟢 Low Priority",    by_priority.get("Low", 0))

                # Styled table
                if not df.empty:
                    st.markdown("### 📋 Test Cases")
                    type_col = get_type_column(df)
                    if type_col and type_col in df.columns:
                        styled = df.style.map(color_type_row, subset=[type_col]).set_properties(**{"font-size": "12px"})
                    else:
                        styled = df.style.set_properties(**{"font-size": "12px"})
                    st.dataframe(styled, use_container_width=True, height=500)
                else:
                    st.warning("Could not parse into a table. Showing raw output:")
                    st.code(raw_output, language="markdown")

                # ── DOWNLOADS ─────────────────────────────────────────────────
                st.markdown("### 📥 Export")

                st.caption("**Standard Formats**")
                dl1, dl2, dl3, dl4 = st.columns(4)
                if not df.empty:
                    excel_bytes = to_excel(df, story_title=story_title)
                    dl1.download_button("📊 Excel", excel_bytes, f"{tc_id_prefix}_test_cases.xlsx",
                        "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", use_container_width=True)
                    dl2.download_button("📄 CSV", to_csv(df), f"{tc_id_prefix}_test_cases.csv",
                        "text/csv", use_container_width=True)
                    dl3.download_button("🔣 JSON", to_json(df), f"{tc_id_prefix}_test_cases.json",
                        "application/json", use_container_width=True)
                dl4.download_button("📝 Markdown", to_markdown(df) if not df.empty else raw_output,
                    f"{tc_id_prefix}_test_cases.md", "text/markdown", use_container_width=True)

                if not df.empty:
                    st.caption("**Tool Integrations**")
                    ji1, ji2, ji3 = st.columns(3)
                    ji1.download_button("🟦 Jira CSV", to_jira_csv(df),
                        f"{tc_id_prefix}_jira_import.csv", "text/csv", use_container_width=True,
                        help="Import directly into Jira via Issues > Import CSV")
                    ji2.download_button("🟩 TestRail CSV", to_testrail_csv(df),
                        f"{tc_id_prefix}_testrail_import.csv", "text/csv", use_container_width=True,
                        help="Import into TestRail via Test Cases > Import Cases > CSV")

                    # FIX #1 + FIX #3: Gherkin button — uniform height + correct parse on convert
                    if not use_gherkin:
                        if ji3.button("🔄 Convert to Gherkin", use_container_width=True,
                                      help="Re-format all test steps to Given/When/Then"):
                            with st.spinner("Converting steps to Gherkin format..."):
                                g_df = _do_gherkin_conversion(df)
                                if g_df is not None:
                                    st.session_state.current_df = g_df
                                    st.success("✅ Steps converted to Gherkin! Download again above.")
                                    st.rerun()
                                else:
                                    st.error("Conversion failed — try again.")
                    else:
                        ji3.button("✓ Gherkin Active", use_container_width=True, disabled=True)

            except Exception as e:
                progress.empty()
                st.error(f"❌ Error: {e}")
                st.caption("Try reducing story length or check your API key quota.")

    elif st.session_state.current_df is not None:
        # ── Persisted results from history ───────────────────────────────────
        df = st.session_state.current_df
        if not df.empty:
            st.divider()
            st.markdown("### 📋 Last Generated Test Cases")
            stats   = get_statistics(df)
            cm      = st.columns(5)
            by_type = stats.get("by_type", {})
            type_emojis = {"POSITIVE": "✅", "NEGATIVE": "❌", "BOUNDARY": "📏", "EDGE": "⚡", "REGRESSION": "🔁"}
            for i, (tc_type, emoji) in enumerate(type_emojis.items()):
                cm[i].metric(f"{emoji} {tc_type.title()}", by_type.get(tc_type, 0))

            type_col = get_type_column(df)
            if type_col and type_col in df.columns:
                styled = df.style.map(color_type_row, subset=[type_col]).set_properties(**{"font-size": "12px"})
            else:
                styled = df.style.set_properties(**{"font-size": "12px"})
            st.dataframe(styled, use_container_width=True, height=400)

            # ── Downloads (persisted) ─────────────────────────────────────────
            st.markdown("### 📥 Export")
            _story_title = st.session_state.current_story.strip().split("\n")[0][:50] if st.session_state.current_story else "test_cases"
            _prefix = st.session_state.get("tc_id_prefix", "TC")

            st.caption("**Standard Formats**")
            dl1, dl2, dl3, dl4 = st.columns(4)
            excel_bytes = to_excel(df, story_title=_story_title)
            dl1.download_button("📊 Excel", excel_bytes, f"{_prefix}_test_cases.xlsx",
                "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                use_container_width=True, key="dl_excel_persist")
            dl2.download_button("📄 CSV", to_csv(df), f"{_prefix}_test_cases.csv",
                "text/csv", use_container_width=True, key="dl_csv_persist")
            dl3.download_button("🔣 JSON", to_json(df), f"{_prefix}_test_cases.json",
                "application/json", use_container_width=True, key="dl_json_persist")
            dl4.download_button("📝 Markdown", to_markdown(df), f"{_prefix}_test_cases.md",
                "text/markdown", use_container_width=True, key="dl_md_persist")

            st.caption("**Tool Integrations**")
            pji1, pji2, pji3 = st.columns(3)
            pji1.download_button("🟦 Jira CSV", to_jira_csv(df), f"{_prefix}_jira_import.csv",
                "text/csv", use_container_width=True, key="dl_jira_persist",
                help="Import directly into Jira via Issues > Import CSV")
            pji2.download_button("🟩 TestRail CSV", to_testrail_csv(df),
                f"{_prefix}_testrail_import.csv", "text/csv",
                use_container_width=True, key="dl_testrail_persist",
                help="Import into TestRail via Test Cases > Import Cases > CSV")

            _use_gherkin = st.session_state.get("use_gherkin", False)
            if not _use_gherkin:
                # FIX #1 + FIX #3: uniform height + correct parse on convert
                if pji3.button("🔄 Convert to Gherkin", use_container_width=True, key="gherkin_persist",
                               help="Re-format all test steps to Given/When/Then"):
                    with st.spinner("Converting steps to Gherkin format..."):
                        g_df = _do_gherkin_conversion(df)
                        if g_df is not None:
                            st.session_state.current_df = g_df
                            st.success("✅ Steps converted to Gherkin! Download again above.")
                            st.rerun()
                        else:
                            st.error("Conversion failed — try again.")
            else:
                pji3.button("✓ Gherkin Active", use_container_width=True, disabled=True, key="gherkin_active_persist")


# ════════════════════════════════════════════════════════════════════════════
# TAB 2 — ANALYTICS
# ════════════════════════════════════════════════════════════════════════════
with tab2:
    df = st.session_state.current_df

    if df is None or df.empty:
        st.info("📊 Generate test cases first to see analytics.")
    else:
        stats = get_statistics(df)
        st.markdown("### 📊 Test Coverage Analytics")

        c1, c2 = st.columns(2)

        # Donut — by type
        with c1:
            by_type = stats.get("by_type", {})
            if by_type:
                colors = {
                    "POSITIVE": "#4ade80", "NEGATIVE": "#f87171",
                    "BOUNDARY": "#fbbf24", "EDGE": "#38bdf8",
                    "REGRESSION": "#c084fc", "PERFORMANCE": "#fb923c",
                    "SECURITY": "#e11d48", "USABILITY": "#a78bfa",
                }
                fig = go.Figure(data=[go.Pie(
                    labels=list(by_type.keys()),
                    values=list(by_type.values()),
                    hole=0.55,
                    marker_colors=[colors.get(t, "#888") for t in by_type.keys()],
                    textinfo="label+value",
                    hovertemplate="%{label}: %{value} TCs<extra></extra>",
                )])
                fig.update_layout(
                    title="Test Cases by Type",
                    paper_bgcolor="rgba(0,0,0,0)",
                    plot_bgcolor="rgba(0,0,0,0)",
                    font_color="#E8E8F0",
                    showlegend=True,
                    height=350,
                )
                st.plotly_chart(fig, use_container_width=True)

        # Bar — by priority
        with c2:
            by_priority = stats.get("by_priority", {})
            if by_priority:
                priority_colors = {"High": "#f87171", "Medium": "#fbbf24", "Low": "#4ade80"}
                fig2 = go.Figure(data=[go.Bar(
                    x=list(by_priority.keys()),
                    y=list(by_priority.values()),
                    marker_color=[priority_colors.get(p, "#888") for p in by_priority.keys()],
                    text=list(by_priority.values()),
                    textposition="outside",
                )])
                fig2.update_layout(
                    title="Test Cases by Priority",
                    paper_bgcolor="rgba(0,0,0,0)",
                    plot_bgcolor="rgba(0,0,0,0)",
                    font_color="#E8E8F0",
                    height=350,
                    xaxis_title="Priority",
                    yaxis_title="Count",
                )
                st.plotly_chart(fig2, use_container_width=True)

        # Coverage gauge
        st.markdown("### 🎯 Coverage Score")
        type_weights  = {"POSITIVE": 20, "NEGATIVE": 25, "BOUNDARY": 20, "EDGE": 20, "REGRESSION": 15}
        covered_types = set(by_type.keys())
        coverage_pct  = sum(w for t, w in type_weights.items() if t in covered_types)

        fig3 = go.Figure(go.Indicator(
            mode="gauge+number+delta",
            value=coverage_pct,
            delta={"reference": 80, "increasing": {"color": "#4ade80"}},
            gauge={
                "axis": {"range": [0, 100]},
                "bar":  {"color": "#667eea"},
                "steps": [
                    {"range": [0, 40],  "color": "#4a1a1a"},
                    {"range": [40, 70], "color": "#4a3a1a"},
                    {"range": [70, 100],"color": "#1a4731"},
                ],
                "threshold": {"line": {"color": "white", "width": 3}, "value": 80},
            },
            title={"text": "Type Coverage Score (%)"},
        ))
        fig3.update_layout(
            paper_bgcolor="rgba(0,0,0,0)",
            font_color="#E8E8F0",
            height=280,
        )
        st.plotly_chart(fig3, use_container_width=True)

        # Breakdown table
        st.markdown("### 📋 Breakdown Table")
        breakdown = []
        for t, count in by_type.items():
            breakdown.append({
                "Type": t,
                "Count": count,
                "% of Total": f"{round(count / stats['total'] * 100, 1)}%",
                "Coverage": "✅ Covered",
            })
        for t in ["POSITIVE", "NEGATIVE", "BOUNDARY", "EDGE", "REGRESSION"]:
            if t not in by_type:
                breakdown.append({"Type": t, "Count": 0, "% of Total": "0%", "Coverage": "❌ Missing"})
        if breakdown:
            st.dataframe(pd.DataFrame(breakdown), use_container_width=True)


# ════════════════════════════════════════════════════════════════════════════
# TAB 3 — EDITOR
# ════════════════════════════════════════════════════════════════════════════
with tab3:
    df = st.session_state.current_df

    if df is None or df.empty:
        st.info("📝 Generate test cases first to edit them.")
    else:
        st.markdown("### ✏️ Inline Test Case Editor")
        st.caption("Edit directly in the table below. Download updated version when done.")

        _col_config = {}
        if "TC_ID" in df.columns:
            _col_config["TC_ID"] = st.column_config.TextColumn("TC ID", width="small")
        _type_col = get_type_column(df)
        if _type_col and _type_col in df.columns:
            _col_config[_type_col] = st.column_config.SelectboxColumn(
                _type_col, options=["POSITIVE", "NEGATIVE", "BOUNDARY", "EDGE", "REGRESSION", "PERFORMANCE", "SECURITY"]
            )
        if "Priority" in df.columns:
            _col_config["Priority"] = st.column_config.SelectboxColumn(
                "Priority", options=["High", "Medium", "Low"]
            )
        _status_col = next((c for c in df.columns if "status" in c.lower()), None)
        if _status_col:
            _col_config[_status_col] = st.column_config.SelectboxColumn(
                _status_col, options=["Not Run", "Pass", "Fail", "Blocked", "In Progress"]
            )

        edited_df = st.data_editor(
            df,
            use_container_width=True,
            num_rows="dynamic",
            column_config=_col_config,
            height=500,
        )

        col_save, col_export = st.columns([1, 2])
        if col_save.button("💾 Save Changes"):
            st.session_state.current_df = edited_df
            st.success("Changes saved!")

        dl1, dl2, dl3 = col_export.columns(3)
        excel_bytes = to_excel(edited_df, "Edited Test Suite")
        dl1.download_button("📊 Excel", excel_bytes, "edited_tc.xlsx", use_container_width=True)
        dl2.download_button("📄 CSV", to_csv(edited_df), "edited_tc.csv", use_container_width=True)
        dl3.download_button("🔣 JSON", to_json(edited_df), "edited_tc.json", use_container_width=True)

        st.divider()
        st.markdown("### ➕ Refine / Add More Test Cases")
        refinement_feedback = st.text_area(
            "What should the AI add or change?",
            placeholder="e.g. Add more security test cases, include OTP validation scenarios, test rate limiting...",
            height=100,
        )
        if st.button("🤖 Generate Additional Test Cases"):
            if not api_key:
                st.error("Add API Key in sidebar")
            elif not refinement_feedback.strip():
                st.error("Enter feedback above")
            else:
                with st.spinner("Generating additional test cases..."):
                    client = get_client()
                    prompt = build_refinement_prompt(
                        st.session_state.current_story,
                        to_markdown(edited_df),
                        refinement_feedback,
                    )
                    raw = client.generate(prompt)
                    # Use the saved format context for consistent parsing
                    _saved_use_ref = st.session_state.get("last_use_ref", False)
                    new_df = smart_parse(raw, "Markdown Table", use_reference=_saved_use_ref)
                    if not new_df.empty:
                        combined = pd.concat([edited_df, new_df], ignore_index=True)
                        st.session_state.current_df = combined
                        st.success(f"✅ Added {len(new_df)} more test cases!")
                        st.rerun()
                    else:
                        st.error("Couldn't parse additional test cases. Try again.")


# ════════════════════════════════════════════════════════════════════════════
# TAB 4 — AUTOMATION
# ════════════════════════════════════════════════════════════════════════════
with tab4:
    df = st.session_state.current_df

    if df is None or df.empty:
        st.info("🤖 Generate test cases first to see automation analysis.")
        st.markdown("""
        **What this tab does:**
        - Scans all your generated TCs and classifies each one as Automate / Partial / Manual
        - Detects common patterns: shared pages, repeated actions, data-driven opportunities
        - Generates **two Java files** ready to drop into your Maven project:
          - `BaseTest.java` — WebDriver lifecycle, helpers, auto-screenshot on failure
          - `AutoCaseTestSuite.java` — all automatable TCs as `@Test` methods extending BaseTest
        - Uses **TestNG** + **Page Object Model** with `PageFactory` — production-ready pattern
        - Includes `testng.xml` runner config and `pom.xml` dependencies
        """)
    else:
        st.markdown("### 🤖 Selenium Java Automation Analysis")
        st.caption(f"Analyzing {len(df)} test cases for automation feasibility")

        col_run, col_info = st.columns([1, 2])
        with col_run:
            run_auto = st.button(
                "⚙️ Analyze & Generate Code",
                type="primary",
                use_container_width=True,
                help="AI will classify each TC and generate a Selenium Java skeleton",
            )
            if st.session_state.automation_result:
                if st.button("🔄 Re-analyze", use_container_width=True):
                    st.session_state.automation_result = None
                    st.session_state.basetest_code = ""
                    st.rerun()

        with col_info:
            st.markdown("""
<div style="background: rgba(102,126,234,0.1); border: 1px solid rgba(102,126,234,0.25);
     border-radius: 10px; padding: 10px 14px; font-size: 0.88rem;">
    <b>Framework:</b> Selenium WebDriver 4 + TestNG + Page Object Model<br>
    <b>Language:</b> Java &nbsp;|&nbsp; <b>Build:</b> Maven / Gradle compatible<br>
    <b>Output:</b> Two <code>.java</code> files — <code>BaseTest.java</code> + <code>AutoCaseTestSuite.java</code>
</div>
""", unsafe_allow_html=True)

        # ── Run Analysis ─────────────────────────────────────────────────────
        if run_auto:
            if not api_key:
                st.error("🔑 Please add your API Key in the sidebar first!")
            else:
                try:
                    client = get_client()
                    tc_markdown = to_markdown(df)

                    # ── Step 1: Classifications + Summary (JSON only) ─────────
                    with st.spinner("🔍 Step 1/2 — Classifying test cases..."):
                        analysis_prompt = build_automation_analysis_prompt(tc_markdown)
                        raw_json = client.generate(analysis_prompt)

                        # Strip markdown fences if present
                        raw_json = raw_json.strip()
                        if raw_json.startswith("```"):
                            raw_json = "\n".join(raw_json.split("\n")[1:])
                        if raw_json.endswith("```"):
                            raw_json = "\n".join(raw_json.split("\n")[:-1])

                        analysis_data = json.loads(raw_json.strip())

                    # ── Step 2: Java Code (plain text, no JSON) ───────────────
                    with st.spinner("☕ Step 2/3 — Generating AutoCaseTestSuite.java..."):
                        classifications = analysis_data.get("classifications", [])
                        common_pages = analysis_data.get("summary", {}).get("common_pages", [])
                        java_prompt = build_automation_java_prompt(tc_markdown, classifications, common_pages)
                        java_code = client.generate(java_prompt)
                        java_code = java_code.strip()
                        if java_code.startswith("```"):
                            java_code = "\n".join(java_code.split("\n")[1:])
                        if java_code.endswith("```"):
                            java_code = "\n".join(java_code.split("\n")[:-1])
                        analysis_data["java_code"] = java_code.strip()

                    # ── Step 3: BaseTest.java (plain text) ────────────────────
                    with st.spinner("🏗️ Step 3/3 — Generating BaseTest.java..."):
                        basetest_prompt = build_automation_basetest_prompt(common_pages)
                        basetest_code = client.generate(basetest_prompt)
                        basetest_code = basetest_code.strip()
                        if basetest_code.startswith("```"):
                            basetest_code = "\n".join(basetest_code.split("\n")[1:])
                        if basetest_code.endswith("```"):
                            basetest_code = "\n".join(basetest_code.split("\n")[:-1])
                        st.session_state.basetest_code = basetest_code.strip()

                    st.session_state.automation_result = analysis_data
                    st.rerun()

                except json.JSONDecodeError as e:
                    st.error(f"❌ Could not parse classification response: {e}")
                    st.caption("Try switching to Gemini 1.5 Pro or GPT-4o for better structured output.")
                except Exception as e:
                    st.error(f"❌ Analysis failed: {e}")
                    st.caption("Check your API key and quota, then try again.")

        # ── Display Results ───────────────────────────────────────────────────
        result = st.session_state.automation_result
        if result:
            summary = result.get("summary", {})
            classifications = result.get("classifications", [])
            java_code = result.get("java_code", "")

            # ── KPI Row ───────────────────────────────────────────────────────
            st.divider()
            k1, k2, k3, k4, k5 = st.columns(5)
            k1.metric("📦 Total TCs", summary.get("total_tcs", len(df)))
            k2.metric("✅ Automate", summary.get("automate_count", 0))
            k3.metric("⚠️ Partial", summary.get("partial_count", 0))
            k4.metric("🖐️ Manual", summary.get("manual_count", 0))
            coverage = summary.get("automation_coverage_pct", 0)
            k5.metric("🎯 Coverage", f"{coverage}%")

            # ── Coverage Bar ─────────────────────────────────────────────────
            st.markdown("#### Automation Coverage")
            auto_c  = summary.get("automate_count", 0)
            part_c  = summary.get("partial_count", 0)
            man_c   = summary.get("manual_count", 0)
            total_c = max(summary.get("total_tcs", 1), 1)

            fig_auto = go.Figure()
            fig_auto.add_trace(go.Bar(name="Automate", x=["Coverage"], y=[auto_c],
                marker_color="#4ade80", text=[f"{auto_c} TCs"], textposition="inside"))
            fig_auto.add_trace(go.Bar(name="Partial",  x=["Coverage"], y=[part_c],
                marker_color="#fbbf24", text=[f"{part_c} TCs"], textposition="inside"))
            fig_auto.add_trace(go.Bar(name="Manual",   x=["Coverage"], y=[man_c],
                marker_color="#f87171", text=[f"{man_c} TCs"], textposition="inside"))
            fig_auto.update_layout(
                barmode="stack", height=160,
                paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                font_color="#E8E8F0", showlegend=True,
                margin=dict(t=10, b=10, l=0, r=0),
                legend=dict(orientation="h", y=1.3),
            )
            fig_auto.update_xaxes(visible=False)
            st.plotly_chart(fig_auto, use_container_width=True)

            # ── Summary Info ─────────────────────────────────────────────────
            inf1, inf2 = st.columns(2)
            with inf1:
                st.markdown("**🔍 Common Pages Detected**")
                for pg in summary.get("common_pages", []):
                    st.markdown(f"- `{pg}`")
            with inf2:
                st.markdown("**⚡ Common Actions Detected**")
                for ac in summary.get("common_actions", []):
                    st.markdown(f"- `{ac}`")

            inf3, inf4 = st.columns(2)
            inf3.info(f"🛠️ **Framework:** {summary.get('recommended_framework', 'Selenium Java + JUnit 5')}")
            inf4.info(f"⏱️ **Estimated Automation Time:** {summary.get('estimated_automation_time', 'N/A')}")

            # ── Per-TC Classification Table ───────────────────────────────────
            st.divider()
            st.markdown("#### 📋 Per-TC Automation Classification")

            verdict_colors = {"AUTOMATE": "✅", "PARTIAL": "⚠️", "MANUAL": "🖐️"}
            if classifications:
                cls_df = pd.DataFrame(classifications)
                cls_df["verdict"] = cls_df["verdict"].apply(
                    lambda v: f"{verdict_colors.get(v, '')} {v}"
                )
                # Rename for display
                cls_df = cls_df.rename(columns={
                    "tc_id": "TC ID",
                    "title": "Title",
                    "verdict": "Verdict",
                    "reason": "Reason",
                    "selenium_action": "Selenium Action",
                })

                def color_verdict(val):
                    if "AUTOMATE" in str(val): return "background-color: #1a4731; color: #4ade80"
                    if "PARTIAL"  in str(val): return "background-color: #4a3a1a; color: #fbbf24"
                    if "MANUAL"   in str(val): return "background-color: #4a1a1a; color: #f87171"
                    return ""

                styled_cls = cls_df.style.map(color_verdict, subset=["Verdict"])
                st.dataframe(styled_cls, use_container_width=True, height=400)

            # ── Java Code ────────────────────────────────────────────────────
            st.divider()
            st.markdown("#### ☕ Generated Java Files")
            st.caption("Two files generated — drop both into `src/test/java` in your Maven project")

            file_tab1, file_tab2 = st.tabs(["📄 AutoCaseTestSuite.java", "🏗️ BaseTest.java"])

            _prefix = st.session_state.get("tc_id_prefix", "TC")

            with file_tab1:
                if java_code:
                    java_display = java_code.replace("\\n", "\n").replace("\\t", "\t")
                    st.code(java_display, language="java")
                    st.download_button(
                        "☕ Download AutoCaseTestSuite.java",
                        data=to_java_file(java_display, "AutoCaseTestSuite"),
                        file_name=f"AutoCaseTestSuite.java",
                        mime="text/x-java-source",
                        use_container_width=False,
                        key="dl_main_java",
                    )
                else:
                    st.warning("Main test class not generated — try re-analyzing.")

            with file_tab2:
                basetest = st.session_state.basetest_code
                if basetest:
                    basetest_display = basetest.replace("\\n", "\n").replace("\\t", "\t")
                    st.code(basetest_display, language="java")
                    st.download_button(
                        "🏗️ Download BaseTest.java",
                        data=to_java_file(basetest_display, "BaseTest"),
                        file_name="BaseTest.java",
                        mime="text/x-java-source",
                        use_container_width=False,
                        key="dl_basetest_java",
                    )
                else:
                    st.warning("BaseTest not generated — try re-analyzing.")

            # ── pom.xml ───────────────────────────────────────────────────────
            st.divider()
            st.markdown("#### 📦 Maven `pom.xml` Dependencies")
            st.caption("Add these to your pom.xml to run the generated tests")
            pom_content = """<dependencies>
    <!-- Selenium WebDriver -->
    <dependency>
        <groupId>org.seleniumhq.selenium</groupId>
        <artifactId>selenium-java</artifactId>
        <version>4.18.1</version>
    </dependency>

    <!-- TestNG -->
    <dependency>
        <groupId>org.testng</groupId>
        <artifactId>testng</artifactId>
        <version>7.9.0</version>
        <scope>test</scope>
    </dependency>

    <!-- WebDriverManager (auto chromedriver setup) -->
    <dependency>
        <groupId>io.github.bonigarcia</groupId>
        <artifactId>webdrivermanager</artifactId>
        <version>5.7.0</version>
        <scope>test</scope>
    </dependency>
</dependencies>

<!-- Build plugin to run TestNG -->
<build>
    <plugins>
        <plugin>
            <groupId>org.apache.maven.plugins</groupId>
            <artifactId>maven-surefire-plugin</artifactId>
            <version>3.2.5</version>
            <configuration>
                <suiteXmlFiles>
                    <suiteXmlFile>testng.xml</suiteXmlFile>
                </suiteXmlFiles>
            </configuration>
        </plugin>
    </plugins>
</build>"""
            st.code(pom_content, language="xml")
            st.download_button(
                "📦 Download pom.xml snippet",
                data=pom_content,
                file_name="pom_dependencies.xml",
                mime="text/xml",
                use_container_width=False,
                key="dl_pom",
            )


# ════════════════════════════════════════════════════════════════════════════
# TAB 5 — HELP
# ════════════════════════════════════════════════════════════════════════════
with tab5:
    st.markdown("## 📖 How to Use This App")

    with st.expander("🚀 Quick Start (3 steps)", expanded=True):
        st.markdown("""
1. **Get a free Gemini API key** at [aistudio.google.com](https://aistudio.google.com/app/apikey) — completely free, no credit card
2. **Paste your API key** in the sidebar and click Validate
3. **Paste your User Story** → Click **Analyze Story** → Click **Generate Test Cases**
        """)

    with st.expander("🆕 New: I Don't Know What a User Story Is!"):
        st.markdown("""
**No worries — there are 3 ways to get started:**

**Option A — Load an Example** *(fastest way to try the tool)*
- In the Generate tab, look for the **"Load an Example Story"** dropdown
- Pick Login, Payment, or Search — it pre-fills a complete User Story for you
- Hit Analyze then Generate and see it work immediately!

**Option B — Plain English Mode** *(no QA knowledge needed)*
- Select the **"💬 Plain English (No User Story?)"** input mode
- Describe the feature the way you'd explain it to a friend
- The AI converts it to a proper User Story first, then you generate TCs
- Example: *"Build a login page. Wrong password shows error. 3 fails = account locked."*

**Option C — Write your own** *(for QA professionals)*
- Follow the User Story format below
        """)

    with st.expander("📄 User Story Format (Best Results)"):
        st.code("""
Background:
  [Context about the system/user]

User Story:
  As a [role], I want to [goal] so that [benefit]

Acceptance Criteria:
  AC1: [Specific testable criterion]
  AC2: [Specific testable criterion]
  AC3: [Specific testable criterion]
  ...

Additional Notes:
  - [Any constraints, dependencies, non-functional requirements]
        """, language="text")
        st.info("💡 The more Acceptance Criteria you add, the more targeted your test cases will be. Aim for at least 4-6 ACs.")

    with st.expander("⚠️ Will it work without the standard format?"):
        st.markdown("""
**Short answer: Yes, but quality will be lower.**

The AI will still generate test cases from any text, but here's what you lose without proper formatting:

| Without format | With proper format |
|---|---|
| Vague, generic test cases | Targeted, AC-specific test cases |
| Inaccurate Story Analysis (AC count, risk) | Accurate risk assessment |
| May miss key scenarios | Covers all acceptance criteria |
| Generic preconditions | Feature-specific preconditions |

**Recommendation:** Use the **Plain English mode** if you're unsure — it fixes the format automatically!
        """)

    with st.expander("🎛️ Settings Guide"):
        st.markdown("""
| Setting | Description |
|---|---|
| **Model** | Flash = faster/free, Pro = smarter, more quota |
| **TC Types** | Choose which test categories to generate |
| **Output Format** | Markdown Table (recommended), JSON (for tools), List |
| **Priority Filter** | Generate only High/Medium/Low if needed |
| **TC ID Prefix** | Custom prefix like `LOGIN`, `PAY`, `REG` |
| **Reference Examples** | Paste a sample to teach the AI your exact format |
        """)

    with st.expander("🧠 Tips for Best Results"):
        st.markdown("""
- **Always Analyze before Generate** — the step indicator shows you where you are
- **More detail = better TCs.** Include field validations, limits, roles, error messages
- **Use the Analyze button first** to understand the story's risk level before generating
- **Reference examples are powerful.** If your team has a specific format, paste one as a sample
- **Refine iteratively.** Use the Editor tab to add more specific cases after initial generation
- **TC ID Prefix.** Use feature codes: `LOGIN_001`, `TRANSFER_001` for traceability
- **Plain English mode** is great for product managers, developers, or anyone new to QA
        """)

    with st.expander("❓ Troubleshooting"):
        st.markdown("""
- **API Key error**: Ensure you're using the right key for the selected model. Get Gemini free at aistudio.google.com
- **Empty table**: The AI output wasn't parseable — switch output format to JSON and try again
- **Blank table after Gherkin convert**: Fixed — conversion now respects your reference format columns
- **Quota exceeded**: Switch to `gemini-1.5-flash` (highest free quota: 15 req/min, 1500/day)
- **Slow generation**: Normal — the AI streams output in real time. Flash model is fastest
- **Missing test types**: The AI may not generate all types if the story doesn't have enough detail
- **Plain English conversion is wrong**: Edit the converted story in the text box before generating
- **Analysis missing context**: Make sure ACs are numbered (AC1, AC2...) — each gets its own detected entry
        """)

    st.divider()
    st.markdown("Built with Streamlit + Google Gemini | [Get API Key](https://aistudio.google.com/app/apikey)")
