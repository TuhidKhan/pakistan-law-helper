"""
Step 8: Pakistan Law Helper - Streamlit Web App (app.py)
---------------------------------------------------------
Main web interface. It contains:
  - A slim, permanent legal disclaimer (Rule 4 - must always be on the page).
  - A sidebar with a province selector, loaded laws and example questions.
  - A question box with a verified answer card.
  - A sources panel showing the original law text used for the answer.
  - A footer with developer credits.
"""

import streamlit as st
from utils.llm import (
    extract_mentioned_sections,
    generate_answer,
    validate_answer_sections,
)
from utils.search import get_chroma_collection, hybrid_search, load_chunks


# Basic page settings (title and wide layout)
st.set_page_config(page_title="Pakistan Law Helper", layout="wide")

# Custom CSS: serif headings, green palette, compact disclaimer
st.markdown(
    """
<style>
@import url('https://fonts.googleapis.com/css2?family=Libre+Caslon+Text:wght@400;700&family=IBM+Plex+Sans:wght@400;500;600&family=Noto+Nastaliq+Urdu:wght@400;600&display=swap');

html, body, [class*="css"], .stMarkdown, .stTextArea textarea, .stSelectbox {
    font-family: 'IBM Plex Sans', sans-serif;
}
h1, h2, h3, .law-title { font-family: 'Libre Caslon Text', serif !important; color: #0f3d2e; }
#MainMenu, footer { visibility: hidden; }
[data-testid="stMainBlockContainer"] { padding-top: 1.6rem; max-width: 1180px; }

/* Compact, permanent disclaimer (Rule 4) */
.disclaimer {
    background: #fbf4e4; border-left: 4px solid #b8892b; padding: 8px 14px;
    border-radius: 4px; color: #4a3b16; font-size: 0.88rem; margin: 4px 0 18px;
}

/* Answer card */
.answer {
    background: #ffffff; border: 1px solid #d9e3dd; border-top: 4px solid #0f3d2e;
    border-radius: 6px; padding: 18px 20px; line-height: 1.7; font-size: 1.02rem;
    white-space: pre-wrap; margin-top: 10px;
}
.answer.warn { border-top-color: #b8892b; }
.answer.stop { border-top-color: #9b2c2c; }
.answer .urdu-text { font-family: 'Noto Nastaliq Urdu', serif; line-height: 2.3; font-size: 1.05rem; }

/* Pills (status, model, section badges) */
.pill {
    display: inline-block; background: #eef3f0; color: #0f3d2e; border-radius: 999px;
    padding: 3px 10px; margin: 0 6px 6px 0; font-size: 0.83rem; font-weight: 500;
}
.pill.ok   { background: #dcefe4; font-weight: 600; }
.pill.warn { background: #f7ecd0; color: #6b4a0b; font-weight: 600; }
.pill.stop { background: #f6dcdc; color: #7a1f1f; font-weight: 600; }
.meta { color: #5d6b64; font-size: 0.8rem; margin-top: 10px; }
.sec-head { font-weight: 600; color: #0f3d2e; }

/* Sidebar */
section[data-testid="stSidebar"] { background-color: #0f3d2e; }
section[data-testid="stSidebar"] * { color: #e6f0ea; }
section[data-testid="stSidebar"] hr { border-color: #2a5c49; }
.sidebar-law {
    background-color: #17503c; padding: 8px 12px; border-radius: 6px;
    margin-bottom: 8px; font-size: 0.88rem; border-left: 3px solid #b8892b;
}
section[data-testid="stSidebar"] .stButton > button {
    background-color: #17503c; color: #ffffff; border: 1px solid #2f6b55;
    border-radius: 6px; text-align: left; font-size: 0.85rem; padding: 8px 12px;
    white-space: normal;
}
section[data-testid="stSidebar"] .stButton > button:hover {
    background-color: #1f6a4f; border-color: #b8892b; color: #ffffff;
}

/* Main action button */
div[data-testid="stMainBlockContainer"] .stButton > button[kind="primary"] {
    background-color: #0f3d2e; color: #ffffff; border: none; border-radius: 6px;
    font-weight: 600; padding: 10px 0;
}
div[data-testid="stMainBlockContainer"] .stButton > button[kind="primary"]:hover {
    background-color: #b8892b; color: #ffffff;
}

/* Source expanders */
div[data-testid="stExpander"] { background: #ffffff; border: 1px solid #d9e3dd; border-radius: 6px; }
div[data-testid="stExpander"] summary { font-weight: 600; color: #0f3d2e; }

/* Footer */
.dev-footer {
    margin-top: 40px; padding-top: 14px; border-top: 1px solid #d9e3dd;
    text-align: center; color: #5d6b64; font-size: 0.88rem;
}
.dev-footer a { color: #0f3d2e; font-weight: 600; text-decoration: none; margin: 0 6px; }
.dev-footer a:hover { color: #b8892b; text-decoration: underline; }

/* Example buttons wrap onto a second line on narrow screens */
[data-testid="stButtonGroup"], [data-testid="stButtonGroup"] > div { flex-wrap: wrap !important; overflow: visible !important; }
</style>
""",
    unsafe_allow_html=True,
)


@st.cache_resource
def init_database():
    """Loads chunks and checks the committed ChromaDB. It never rebuilds embeddings."""
    if get_chroma_collection().count() == 0:
        st.error(
            "The vector database (data/chroma_db) is missing or empty. "
            "Build it locally and commit the folder to the repository."
        )
        st.stop()
    return load_chunks()


all_chunks = init_database()

# --- Header ---
st.markdown('<h1 class="law-title" style="margin-bottom:0">Pakistan Law Helper</h1>', unsafe_allow_html=True)
st.caption("Answers grounded strictly in official Pakistani law documents.")

# --- Rule 4: disclaimer must always be visible (kept slim) ---
st.markdown(
    '<div class="disclaimer">'
    "This is information only, not legal advice. Please meet a real lawyer for your own case."
    "</div>",
    unsafe_allow_html=True,
)

# --- Sidebar: province selector, loaded laws, example questions ---
with st.sidebar:
    st.markdown("### Settings")

    # Province selector (keeps Federal and KP laws from mixing)
    province = st.radio(
        "Select jurisdiction",
        options=["Federal", "KP"],
        help="Only one province is searched at a time.",
    )

    st.divider()
    st.markdown(f"### Available Laws ({province})")
    prov_laws = sorted(
        {(c["law_name"], c["year"]) for c in all_chunks if c["province"] == province}
    )
    for name, year in prov_laws:
        st.markdown(
            f'<div class="sidebar-law"><b>{name}</b><br>{year}</div>',
            unsafe_allow_html=True,
        )

    st.divider()
    st.markdown("### Example Questions")
    examples = (
        [
            "What is the procedure for talaq?",
            "How can a husband get permission for a second marriage?",
            "How long does an organization have to form an Inquiry Committee?",
        ]
        if province == "Federal"
        else [
            "Can a landlord charge a fine or premium for a tenancy?",
            "When can a landlord evict a tenant?",
            "What does Section 13-B say about eviction?",
        ]
    )
    for i, ex in enumerate(examples):
        if st.button(ex, use_container_width=True, key=f"example_{province}_{i}"):
            st.session_state["question_input"] = ex

# --- Main layout: answer on the left, sources on the right ---
col_main, col_sources = st.columns([1.35, 1], gap="large")

with col_main:
    st.markdown('<h3 class="law-title">Ask a Question</h3>', unsafe_allow_html=True)
    question = st.text_area(
        "Your question (please ask in English)",
        key="question_input",
        height=110,
        placeholder="Example: What is the legal procedure for talaq? or What does Section 7 say?",
    )

    ask_clicked = st.button("Search and Answer", type="primary", use_container_width=True)

    if ask_clicked:
        if not question.strip():
            st.warning("Please enter a question first.")
        else:
            with st.spinner("Searching and verifying law sections..."):
                # Step 5: Hybrid search (only inside the selected province)
                retrieved = hybrid_search(question.strip(), province=province, top_k=5)
                st.session_state["last_retrieved"] = retrieved

                try:
                    # Step 6: Gemini with automatic Groq fallback
                    answer, model_used = generate_answer(question.strip(), retrieved)

                    # Step 7: Verify every section number in the answer
                    is_valid, invalid_secs = validate_answer_sections(answer, retrieved)

                    st.session_state["last_result"] = {
                        "answer": answer,
                        "model_used": model_used,
                        "is_valid": is_valid,
                        "invalid_secs": invalid_secs,
                        "error": None,
                    }
                except Exception as exc:
                    st.session_state["last_result"] = {
                        "answer": None,
                        "model_used": None,
                        "is_valid": False,
                        "invalid_secs": [],
                        "error": str(exc),
                    }

    # Show the result (if any)
    result = st.session_state.get("last_result")
    if result:
        st.markdown('<h3 class="law-title">Answer</h3>', unsafe_allow_html=True)
        if result["error"]:
            st.markdown(
                f'<span class="pill stop">ERROR</span>'
                f'<div class="answer stop">{result["error"]}</div>',
                unsafe_allow_html=True,
            )
        elif not result["is_valid"]:
            # Step 7 guard: block answers that cite a section not in the retrieved text
            st.markdown(
                '<span class="pill stop">WITHHELD</span>'
                '<div class="answer stop">Safety check failed. The answer cited section number(s) '
                f"{', '.join(result['invalid_secs'])} that were not found in the retrieved law text, "
                "so it has been withheld.</div>",
                unsafe_allow_html=True,
            )
        elif "do not know" in result["answer"].lower() or "nahi pata" in result["answer"].lower():
            # The model correctly said the answer is not in the law files
            st.markdown(
                '<span class="pill warn">NOT FOUND IN LAW FILES</span>'
                f'<span class="pill">Model: {result["model_used"]}</span>'
                f'<div class="answer warn">{result["answer"]}</div>',
                unsafe_allow_html=True,
            )
        else:
            st.markdown(
                '<span class="pill ok">VERIFIED</span>'
                f'<span class="pill">Model: {result["model_used"]}</span>'
                f'<div class="answer">{result["answer"]}</div>',
                unsafe_allow_html=True,
            )

with col_sources:
    st.markdown('<h3 class="law-title">Source Law Sections</h3>', unsafe_allow_html=True)
    retrieved_list = st.session_state.get("last_retrieved", [])
    result = st.session_state.get("last_result")

    if not result or not retrieved_list:
        st.info("The original law sections used to build the answer will appear here after you ask a question.")
    elif result["error"] or not result["is_valid"]:
        st.info("No verified source sections to display because the answer could not be verified.")
    else:
        ans_lower = (result["answer"] or "").lower()
        is_not_found = (
            "do not know" in ans_lower
            or "nahi pata" in ans_lower
            or "cannot assist with illegal" in ans_lower
        )
        if is_not_found:
            # Answer files mein nahi mila — side par unrelated sections mat dikhao
            st.warning("No matching law section was found in the available law files for this question.")
        else:
            # Sirf wohi sections side par dikhao jinhe answer mein cite kiya gaya hai
            cited_nums = set(extract_mentioned_sections(result["answer"]))
            cited_chunks = [
                c for c in retrieved_list
                if str(c["section_number"]).upper() in cited_nums
                and c["law_name"].lower() in ans_lower
            ]
            # Fallback: agar law name exact match na hua ho to section number se match karo
            if not cited_chunks and cited_nums:
                cited_chunks = [
                    c for c in retrieved_list
                    if str(c["section_number"]).upper() in cited_nums
                ]
            display_chunks = cited_chunks if cited_chunks else retrieved_list[:1]

            for idx, chunk in enumerate(display_chunks, start=1):
                label = f"{idx}. {chunk['law_name']} ({chunk['year']}) - Section {chunk['section_number']}"
                with st.expander(label, expanded=(idx == 1)):
                    st.markdown(
                        f'<span class="pill">{chunk["province"]}</span>'
                        f'<span class="pill">Section {chunk["section_number"]}</span>'
                        f'<span class="pill">Score: {chunk["score"]}</span>',
                        unsafe_allow_html=True,
                    )
                    st.text(chunk["text"])

# --- Footer: developer credits ---
st.markdown(
    '<div class="dev-footer">Developed by <b>Tuhid Khan</b> &nbsp;|&nbsp;'
    '<a href="https://www.linkedin.com/in/tuhid-khan/" target="_blank">LinkedIn</a>'
    '<a href="https://github.com/TuhidKhan" target="_blank">GitHub</a></div>',
    unsafe_allow_html=True,
)
