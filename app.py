import html
import io
import re
import time

import streamlit as st
from pypdf import PdfReader

from src import ingest, llm, migrate, pipeline
from src.auth import authenticate, hash_password, load_users, save_users
from src.config import (
    allowed_departments,
    get_groq_key,
    data_path,
    discover_departments,
    load_config,
    save_overrides,
    delete_override,
    override_roles,
    base_roles,
)

cfg = load_config()
ui = cfg["app"]
COMPANY, ASSISTANT = ui["company_name"], ui["assistant_name"]

st.set_page_config(
    page_title=f"{ASSISTANT} | {COMPANY}",
    page_icon=":material/forum:",
    layout="wide",
    initial_sidebar_state="expanded",
)

# --------------------------------------------------------------------- style
st.markdown(
    """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=Noto+Sans+Devanagari:wght@400;600&display=swap');
html { font-size: 17.5px; }
html, body, .stApp, .stMarkdown, .stButton, input, textarea, label, p, li {
    font-family: 'Inter', 'Noto Sans Devanagari', system-ui, -apple-system, 'Segoe UI', sans-serif;
}
.stApp { background: #f4f6fa; color: #1c2333; }
.block-container { padding-top: 1.4rem; padding-bottom: 6rem; max-width: 1080px; }
h1, h2, h3 { color: #14284d; font-weight: 700; letter-spacing: -0.01em; }
[data-testid="stHeader"] { background: transparent; }

/* sidebar */
[data-testid="stSidebar"] { background: #ffffff; border-right: 1px solid #e3e8f0; }
[data-testid="stSidebar"] .block-container { padding-top: 1.2rem; }
.side-brand { font-size: 1.25rem; font-weight: 700; color: #14284d; margin-bottom: 1rem; }
.side-label { font-size: .78rem; font-weight: 600; letter-spacing: .06em; text-transform: uppercase;
              color: #7a8499; margin: 1.3rem 0 .4rem 0; }
.usercard { display: flex; gap: .8rem; align-items: center; background: #f4f6fa;
            border: 1px solid #e3e8f0; border-radius: 12px; padding: .8rem; }
.avatar { width: 2.6rem; height: 2.6rem; border-radius: 50%; background: #1d3b6e; color: #fff;
          display: flex; align-items: center; justify-content: center; font-weight: 600; }
.uname { font-weight: 600; font-size: 1rem; line-height: 1.2; margin-bottom: .2rem; }
.badge { display: inline-block; background: #e3ebf8; color: #1d3b6e; border-radius: 999px;
         padding: .08rem .65rem; font-size: .8rem; font-weight: 600; }
.pill { display: inline-block; background: #fff; border: 1px solid #cfd8e8; color: #34456b;
        border-radius: 999px; padding: .12rem .7rem; margin: 0 .3rem .35rem 0; font-size: .85rem; }
.status-ok { color: #1c7a4a; font-size: .88rem; font-weight: 500; }
.status-no { color: #b4531a; font-size: .88rem; font-weight: 500; }

/* top bar */
.topbar { display: flex; justify-content: space-between; align-items: center; background: #fff;
          border: 1px solid #e3e8f0; border-radius: 14px; padding: 1rem 1.4rem; margin-bottom: 1.4rem; }
.topbar .t1 { font-size: 1.2rem; font-weight: 700; color: #14284d; }
.topbar .t2 { font-size: .92rem; color: #6b7488; }

/* buttons */
[data-testid^="stBaseButton"] { border-radius: 10px; font-weight: 600; padding: .55rem 1.2rem; }
[data-testid="stBaseButton-primary"], [data-testid="stBaseButton-primaryFormSubmit"] {
    background: #1d3b6e; border: 1px solid #1d3b6e; color: #fff; }
[data-testid="stBaseButton-primary"]:hover, [data-testid="stBaseButton-primaryFormSubmit"]:hover {
    background: #14284d; border-color: #14284d; color: #fff; }
.st-key-ghost button, .st-key-ghost [data-testid^="stBaseButton"] {
    background: #fff; color: #1d3b6e; border: 1px solid #c9d2e3; width: 100%; }
.st-key-ghost button:hover { background: #f4f6fa; border-color: #1d3b6e; color: #1d3b6e; }
.st-key-suggest [data-testid^="stBaseButton"] {
    width: 100%; height: auto; min-height: 4.2rem; background: #fff; color: #1d3b6e;
    border: 1px solid #d5dcea; border-radius: 12px; padding: 1rem 1.1rem; justify-content: flex-start; }
.st-key-suggest [data-testid^="stBaseButton"]:hover { border-color: #1d3b6e; background: #f8faff; }
.st-key-suggest button p { text-align: left; font-weight: 500; font-size: 1rem; }

/* chat */
[data-testid="stChatMessage"] { background: #fff; border: 1px solid #e3e8f0; border-radius: 14px;
                                padding: 1rem 1.2rem; margin-bottom: .8rem; }
[data-testid="stChatMessage"] p, [data-testid="stChatMessage"] li { font-size: 1.05rem; line-height: 1.65; }
[data-testid="stChatInput"] { border-radius: 14px; }
[data-testid="stChatInput"] textarea { font-size: 1.05rem; }
.src-pill { display: inline-block; background: #eef3fb; color: #1d3b6e; border-radius: 8px;
            padding: .15rem .6rem; margin: .5rem .4rem 0 0; font-size: .85rem; font-weight: 500; }
.source { background: #f9fafc; border: 1px solid #e3e8f0; border-radius: 10px;
          padding: .8rem 1rem; margin-bottom: .6rem; }
.source .head { font-weight: 600; }
.source .meta { color: #6b7488; font-size: .85rem; margin-bottom: .3rem; }
.source .snip { color: #3c465c; font-size: .95rem; }

/* forms and inputs */
[data-testid="stTextInput"] input, [data-testid="stSelectbox"] div[data-baseweb="select"] > div {
    font-size: 1rem; border-radius: 10px; }
[data-testid="stForm"] { background: #fff; border: 1px solid #e3e8f0; border-radius: 14px; padding: 1.4rem; }

/* login */
.hero { background: #14284d; color: #fff; border-radius: 18px; padding: 2.8rem 2.6rem; min-height: 560px; }
.hero .brand { font-size: 1.15rem; font-weight: 700; letter-spacing: .02em; opacity: .9; margin-bottom: 3rem; }
.hero h1 { color: #fff; font-size: 2.1rem; line-height: 1.25; margin-bottom: 1.2rem; }
.hero p { color: #c9d6ee; font-size: 1.05rem; line-height: 1.6; }
.hero ul { margin-top: 2rem; padding-left: 1.2rem; }
.hero li { color: #e6edfa; font-size: 1.02rem; margin-bottom: .7rem; }
/* ---- polish ---- */
.block-container { max-width: 980px; }
[data-testid="stChatMessage"] { box-shadow: 0 1px 2px rgba(20,40,77,.05); }
[data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarUser"]) {
    flex-direction: row-reverse; margin-left: auto; max-width: 80%;
    background: #e8eef9; border-color: #d3def2; box-shadow: none; }
[data-testid="stChatMessageAvatarAssistant"] { background: #1d3b6e !important; border-radius: 50% !important; }
[data-testid="stChatMessageAvatarAssistant"] * { color: #fff !important; }
[data-testid="stChatMessageAvatarUser"] { background: #fff !important; border-radius: 50% !important; border: 1px solid #c9d2e3; }
[data-testid="stChatMessageAvatarUser"] * { color: #1d3b6e !important; }
[data-testid="stChatMessage"] strong { color: #14284d; }
[data-testid="stChatMessage"] ul { margin: .3rem 0 .3rem 0; }
[data-testid="stChatMessage"] table { border-collapse: collapse; margin: .4rem 0; }
[data-testid="stChatMessage"] th { background: #e3ebf8; color: #14284d; }
[data-testid="stChatMessage"] th, [data-testid="stChatMessage"] td { border: 1px solid #d5dcea; padding: .4rem .7rem; }
sup.cite { background: #e3ebf8; color: #1d3b6e; border-radius: 6px; padding: 0 .38rem; margin-left: .2rem;
           font-size: .72rem; font-weight: 700; vertical-align: super; line-height: 1; }
.src-row { margin-top: .7rem; display: flex; flex-wrap: wrap; align-items: center; gap: .4rem; }
.src-label { font-size: .72rem; font-weight: 700; letter-spacing: .06em; text-transform: uppercase; color: #7a8499; margin-right: .2rem; }
.src-pill { margin: 0 !important; }
.thinking { color: #6b7488; font-size: .98rem; }
[data-testid="stExpander"] { border: none; background: transparent; margin-top: .3rem; }
[data-testid="stExpander"] details { border: 1px solid #e3e8f0; border-radius: 10px; background: #fafbfd; }
[data-testid="stExpander"] summary { font-size: .92rem; color: #4a5671; padding: .45rem .9rem; }
[data-testid="stChatInput"] { box-shadow: 0 2px 10px rgba(20,40,77,.10); border-color: #c9d2e3; }
.st-key-ghost [data-testid^="stBaseButton"] { padding: .45rem .3rem; font-size: .9rem; }
.side-note { margin-top: 1.6rem; font-size: .82rem; color: #7a8499; line-height: 1.5; }
/* ---- theme v2 ---- */
.stApp { background: #fbfcfe; }
[data-testid="stMainBlockContainer"] { max-width: 860px; padding-top: 1.4rem; }
[data-testid="stBottomBlockContainer"] { max-width: 860px; margin: 0 auto; padding-bottom: 1.6rem; }
[data-testid="stBottom"] > div { background: linear-gradient(to top, #fbfcfe 75%, rgba(251,252,254,0)); }
[data-testid="stChatInput"] { background: #fff; border: 1px solid #cfd8e8; border-radius: 28px;
                              box-shadow: 0 6px 22px rgba(20,40,77,.10); }
[data-testid="stChatInput"] textarea { font-size: 1.08rem; }

.pagehead { display: flex; align-items: center; justify-content: space-between;
            padding: .1rem 0 1rem 0; border-bottom: 1px solid #e6eaf2; margin-bottom: 1.2rem; }
.ph-title { font-size: 1.3rem; font-weight: 700; color: #14284d; }
.ph-sub { font-size: .95rem; color: #6b7488; }

[data-testid="stChatMessage"] { background: transparent; border: none; box-shadow: none;
                                padding: .5rem 0; margin-bottom: .5rem; gap: 1rem; }
[data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarUser"]) { margin-left: auto; max-width: 80%; width: fit-content; }
[data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarUser"]) [data-testid="stChatMessageContent"] {
    background: #e9eff9; border-radius: 20px 20px 5px 20px; padding: .8rem 1.2rem; }
[data-testid="stChatMessageAvatarUser"] { display: none; }
[data-testid="stChatMessageAvatarAssistant"] { background: #1d3b6e !important; border-radius: 50% !important; }
[data-testid="stChatMessageAvatarAssistant"] * { color: #fff !important; fill: #fff !important; }
[data-testid="stChatMessage"] p, [data-testid="stChatMessage"] li { font-size: 1.08rem; line-height: 1.7; }

.welcome { text-align: center; margin: 1.2rem 0 1.2rem 0; }
.logo { width: 3.6rem; height: 3.6rem; border-radius: 16px; background: #1d3b6e; color: #fff; font-weight: 700;
        font-size: 1.7rem; display: flex; align-items: center; justify-content: center; margin: 0 auto 1.3rem auto; }
.welcome h1 { font-size: 2.3rem; margin: 0 0 .6rem 0; }
.welcome p { color: #5d687f; font-size: 1.1rem; max-width: 34rem; margin: 0 auto; line-height: 1.6; }
.sug-dept { font-size: .74rem; font-weight: 700; letter-spacing: .07em; text-transform: uppercase;
            color: #7a8499; margin: .9rem 0 .35rem .2rem; }
.logo-sm { display: inline-flex; width: 1.9rem; height: 1.9rem; border-radius: 9px; background: #1d3b6e; color: #fff;
           font-weight: 700; align-items: center; justify-content: center; margin-right: .6rem; font-size: 1rem; }
.side-brand { display: flex; align-items: center; }
[data-testid="stSidebar"] { background: #f5f7fb; }
/* ---- fixes ---- */
[data-testid="stMainBlockContainer"] { padding-top: 3.2rem; }
.st-key-suggest [data-testid^="stBaseButton"] { white-space: normal; text-align: left; min-height: 4.4rem; }
.st-key-suggest [data-testid^="stBaseButton"] p, .st-key-suggest [data-testid^="stBaseButton"] div {
    white-space: normal !important; overflow: visible !important; text-overflow: clip !important; text-align: left; line-height: 1.4; }
[data-testid="stChatInput"], [data-testid="stChatInput"] > div, [data-testid="stChatInput"] textarea { background: #ffffff !important; }
[data-testid="stChatInput"]:focus-within { border-color: #1d3b6e !important; box-shadow: 0 0 0 3px rgba(29,59,110,.14), 0 6px 22px rgba(20,40,77,.10); }
[data-testid="stChatInput"] [data-baseweb] { border-color: transparent !important; }
/* ---- tidy ---- */
[class*="st-key-history"] button, [class*="st-key-history"] button * { white-space: nowrap !important; overflow: hidden; text-overflow: ellipsis; display: block; }
.frow { padding: .32rem .2rem; border-bottom: 1px solid #eef1f6; font-size: .98rem; color: #26324a; }
.frow:last-of-type { border-bottom: none; margin-bottom: .6rem; }
/* ---- v4: plainer answers, hidden hints ---- */
[data-testid="InputInstructions"] { display: none !important; }
[data-testid="stElementContainer"]:has([data-testid="stIFrame"]) { position: absolute !important; width: 0 !important; height: 0 !important;
    margin: 0 !important; padding: 0 !important; overflow: hidden; opacity: 0; pointer-events: none; }
[data-testid="stChatMessageAvatarAssistant"] { display: none !important; }
[data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarAssistant"]) { border-left: 3px solid #1d3b6e; padding-left: 1.1rem; margin-left: .15rem; }
sup.cite { background: #eef2f9; color: #4a5f8a; font-size: .68rem; padding: 0 .3rem; font-weight: 600; margin-left: .15rem; }
.source .snip mark { background: #fff0b8; color: inherit; padding: .05rem .15rem; border-radius: 3px; }
.source .snip .ctx { color: #7a8499; }
/* ---- sidebar v5: light cards ---- */
[data-testid="stSidebar"] { background: #eef2f8; border-right: 1px solid #e0e6f0; }
[data-testid="stSidebarUserContent"] { padding: 0 1rem 1.2rem 1rem; }
[data-testid="stSidebarUserContent"] > div > [data-testid="stVerticalBlock"] { min-height: calc(100vh - 5.5rem); gap: .8rem; }
.sb-brand { display: flex; align-items: center; gap: .7rem; font-size: 1.2rem; font-weight: 700; color: #14284d; margin: .1rem 0 .3rem 0; white-space: nowrap; }
.sb-brand .mark { width: 2.1rem; height: 2.1rem; border-radius: 10px; background: #1d3b6e; color: #fff;
                  display: flex; align-items: center; justify-content: center; font-size: 1.1rem; }
.st-key-newchat button { width: 100%; background: #1d3b6e !important; border: none !important; border-radius: 14px; padding: .75rem 1rem; }
.st-key-newchat button * { color: #fff !important; font-weight: 600; }
.card, .st-key-navcard { background: #fff; border: 1px solid #e3e8f0; border-radius: 16px; box-shadow: 0 1px 3px rgba(20,40,77,.07); }
.card { padding: 1rem 1.1rem; }
.st-key-navcard { padding: .4rem; }
.ctitle { font-size: .72rem; font-weight: 700; letter-spacing: .09em; text-transform: uppercase; color: #7a8499; margin-bottom: .6rem; }
.prow { display: flex; align-items: center; gap: .85rem; }
.av { width: 2.8rem; height: 2.8rem; border-radius: 50%; background: #1d3b6e; color: #fff; font-weight: 700;
      display: flex; align-items: center; justify-content: center; flex: none; }
.un { font-weight: 600; color: #14284d; line-height: 1.25; }
.rolebadge { display: inline-block; margin-top: .25rem; background: #e3ebf8; color: #1d3b6e; border-radius: 999px;
             padding: .05rem .7rem; font-size: .78rem; font-weight: 600; }
.chips { display: flex; flex-wrap: wrap; gap: .4rem; }
.chip { display: inline-flex; align-items: center; gap: .4rem; background: #f4f6fb; border: 1px solid #dfe5f0; border-radius: 999px;
        padding: .15rem .7rem; font-size: .84rem; color: #2c3a58; }
.chip i { width: .5rem; height: .5rem; border-radius: 50%; display: inline-block; }
.cfoot { margin-top: .75rem; font-size: .85rem; color: #6b7488; }
.tips { margin: 0; padding-left: 1.1rem; color: #44506b; font-size: .9rem; line-height: 1.6; }
[data-testid="stSidebar"] [data-testid="stRadioGroup"] { gap: .2rem; }
[data-testid="stSidebar"] [data-testid="stRadioGroup"] label { padding: .55rem .8rem; border-radius: 10px; width: 100%; cursor: pointer; }
[data-testid="stSidebar"] [data-testid="stRadioGroup"] label:hover { background: #f1f4fa; }
[data-testid="stSidebar"] [data-testid="stRadioGroup"] label:has(input:checked) { background: #e3ebf8; }
[data-testid="stSidebar"] [data-testid="stRadioGroup"] label:has(input:checked) p { color: #14284d; font-weight: 600; }
[data-testid="stSidebar"] [data-testid="stRadioGroup"] label > div > div:first-child { display: none; }
[data-testid="stSidebar"] [data-testid="stRadioGroup"] label p { font-size: 1rem; white-space: nowrap; }
.st-key-sidebottom { margin-top: auto; }
.st-key-signout button { width: 100%; background: #fff !important; border: 1px solid #cdd6e6 !important; border-radius: 12px; }
.st-key-signout button * { color: #1d3b6e !important; }
/* ---- sidebar v5 fixes ---- */
[data-testid="stMarkdownContainer"]:has(.card) { margin-bottom: 0 !important; }
[data-testid="stSidebar"][aria-expanded="true"] { min-width: 340px !important; max-width: 340px !important; }
[data-testid="stSidebarUserContent"] { padding-left: .15rem; padding-right: .15rem; }
/* ---- sidebar v5 tidy ---- */
.sb-brand { margin-bottom: .9rem; }
.st-key-newchat, .st-key-signout, .st-key-newchat > div, .st-key-signout > div { width: 100% !important; }
.tips { font-size: .86rem; line-height: 1.55; padding-left: 1.05rem; }
.card { padding: .9rem 1rem; }
/* ---- document list ---- */
[class*="st-key-files_"] [data-testid="stElementContainer"] { width: 100% !important; }
[class*="st-key-files_"] button { width: 100%; justify-content: flex-start; background: transparent !important; border: none !important;
    border-bottom: 1px solid #eef1f6 !important; border-radius: 0; padding: .55rem .4rem; }
[class*="st-key-files_"] button p { font-weight: 500; color: #1d3b6e; text-align: left; }
[class*="st-key-files_"] button:hover { background: #f4f7fc !important; }
/* ---- document list alignment ---- */
[class*="st-key-files_"] button, [class*="st-key-files_"] button > div, [class*="st-key-files_"] button p {
    justify-content: flex-start !important; text-align: left !important; }
</style>
""",
    unsafe_allow_html=True,
)

@st.cache_resource(show_spinner="Starting up. Loading the search model and checking the documents. After an update this can take a minute or two...")
def warm_up():
    """Runs once per app start: loads the search model, applies small data fixes, and rebuilds the
    search index by itself if the documents on disk changed since it was built."""
    ingest.get_embeddings(cfg["models"]["embedding"])
    try:
        migrate.run()
        if not ingest.index_is_current(cfg):
            ingest.build_index(cfg)
    except Exception:
        pass
    return True


warm_up()


def no_autofill():
    """Tell password managers and email-alias extensions to leave the form alone."""
    script = """<script>
    const d = window.parent.document;
    function tag() {
      d.querySelectorAll('input').forEach(i => {
        i.setAttribute('autocomplete', i.type === 'password' ? 'current-password' : 'off');
        ['data-lpignore','data-1p-ignore','data-bwignore','data-protonpass-ignore','data-form-type']
          .forEach(a => i.setAttribute(a, a === 'data-form-type' ? 'other' : 'true'));
      });
    }
    tag(); new MutationObserver(tag).observe(d.body, {childList: true, subtree: true});
    </script>"""
    try:
        if hasattr(st, "iframe"):
            st.iframe(script, height=1)
        else:
            import streamlit.components.v1 as components
            components.html(script, height=0)
    except Exception:
        pass


ss = st.session_state
ss.setdefault("user", None)
ss.setdefault("messages", [])

SUGGESTIONS = {
    "general": ["How many days of annual leave do I get?", "Mujhe saal mein kitni leave milti hai?", "Who are the members of the executive team?"],
    "finance": ["What was Q3 revenue and operating profit?", "Q4 mein marketing ka budget kitna hai?", "What is the Q4 budget for each department?"],
    "hr": ["What is the average salary in Engineering?", "L4 ka salary band kya hai?", "How long is the notice period?"],
    "marketing": ["Which channel produced the most leads in H1?", "How do we position against FinFlow?", "What are our brand colours?"],
    "engineering": ["How fast must on-call respond to a Sev 1?", "Production release kab kar sakte hain?", "What are the API rate limits?"],
}


NO_KEY_MSG = (
    "The assistant is not connected to Groq yet. The administrator needs to add GROQ_API_KEY "
    "to the .env file in the project folder and restart the app."
)


def logout():
    ss.user = None
    ss.messages = []
    ss.page = "Chat"


def new_chat():
    ss.messages = []
    ss.page = "Chat"


def use_suggestion(q):
    ss.pending = q
    ss.page = "Chat"


def render(text):
    """Escapes the text, then turns [1] markers into small citation badges."""
    text = llm.normalize_citations(text)
    text = re.sub(r"\s+(\[\d+\])", r"\1", text)
    text = html.escape(text, quote=False)
    return re.sub(r"\[(\d+)\]", r"<sup class='cite'>\1</sup>", text)


def initials(name):
    return "".join(w[0] for w in name.split()[:2]).upper()


# --------------------------------------------------------------------- login
if not ss.user:
    st.markdown(
        "<style>[data-testid='stSidebar'], [data-testid='stSidebarCollapsedControl'] {display:none}"
        "[data-testid='stMainBlockContainer'] {max-width: 1080px; padding-top: 3rem}"
        ".hero {min-height: 0; padding: 2.4rem 2.4rem 2.6rem 2.4rem} .hero .brand {margin-bottom: 2rem}"
        ".hero h1 {font-size: 1.9rem}</style>",
        unsafe_allow_html=True,
    )
    left, right = st.columns([1.15, 1], gap="large")
    with left:
        st.markdown(
            f"<div class='hero'><div class='brand'>{html.escape(COMPANY)}</div>"
            "<h1>Find what you need in company documents without asking around.</h1>"
            "<p>Ask a question in English, Hinglish or Hindi. You get a direct answer and the exact files it came from.</p>"
            "<ul><li>Every answer cites its source document</li>"
            "<li>You only see documents your role is cleared for</li>"
            "<li>Each department's documents stay separate</li></ul></div>",
            unsafe_allow_html=True,
        )
    with right:
        st.markdown("<div style='height:3.5rem'></div>", unsafe_allow_html=True)
        st.markdown("## Sign in")
        st.caption("Use the account your administrator created for you.")
        with st.form("login"):
            u = st.text_input("Username", autocomplete="off")
            p = st.text_input("Password", type="password", autocomplete="off")
            go = st.form_submit_button("Sign in", type="primary")
        if go:
            user = authenticate(u, p)
            if user:
                ss.user = user
                st.rerun()
            else:
                st.error("That username or password is not right.")
        no_autofill()
        with st.expander("Demo accounts (for this project)"):
            st.markdown(
                "`rohan` / `clevel@123` &nbsp;(sees everything, manages documents)  \n"
                "`aarav` / `finance@123`  \n`meera` / `hr@123`  \n`kabir` / `marketing@123`  \n"
                "`isha` / `engineering@123`  \n`tara` / `intern@123` &nbsp;(general documents only)"
            )
    st.stop()

user = ss.user
is_admin = user["role"] == "clevel"
allowed = allowed_departments(cfg, user["role"])
first = user["name"].split()[0]

# ------------------------------------------------------------------- sidebar
api_key = get_groq_key()
model = cfg["models"].get("chat") or cfg["models"]["chat_options"][0]

DEPT_COLORS = ["#6aa6ff", "#4cc9a4", "#f2b84b", "#e9798c", "#a78bfa", "#5ec3d6"]


def dept_color(d):
    names = discover_departments(cfg)
    return DEPT_COLORS[(names.index(d) if d in names else 0) % len(DEPT_COLORS)]


with st.sidebar:
    st.markdown(
        f"<div class='sb-brand'><span class='mark'>{html.escape(COMPANY[:1])}</span>{html.escape(COMPANY)}</div>",
        unsafe_allow_html=True,
    )
    st.button("New chat", on_click=new_chat, type="primary", icon=":material/add:", key="newchat")

    if is_admin:
        with st.container(key="navcard"):
            page = st.radio(
                "Menu", ["Chat", "Documents & access"], key="page", label_visibility="collapsed",
                format_func=lambda x: {"Chat": ":material/forum:  Chat",
                                       "Documents & access": ":material/folder_open:  Documents & access"}[x],
            )
    else:
        page = "Chat"

    st.markdown(
        f"<div class='card'><div class='prow'><div class='av'>{initials(user['name'])}</div><div>"
        f"<div class='un'>{html.escape(user['name'])}</div>"
        f"<span class='rolebadge'>{html.escape(user['role'])}</span></div></div></div>",
        unsafe_allow_html=True,
    )
    st.markdown(
        "<div class='card'><div class='ctitle'>Your access</div><div class='chips'>"
        + "".join(f"<span class='chip'><i style='background:{dept_color(d)}'></i>{html.escape(d)}</span>" for d in allowed)
        + "</div></div>",
        unsafe_allow_html=True,
    )
    with st.container(key="sidebottom"):
        st.button("Sign out", on_click=logout, icon=":material/logout:", key="signout")
        no_autofill()


def topbar(title, sub):
    st.markdown(
        f"<div class='pagehead'><div><div class='ph-title'>{html.escape(title)}</div>"
        f"<div class='ph-sub'>{html.escape(sub)}</div></div>"
        f"<span class='badge'>{html.escape(user['role'])}</span></div>",
        unsafe_allow_html=True,
    )


# --------------------------------------------------------------- admin screen
@st.dialog("Document", width="large")
def open_document(dept, name):
    """Shows one file. The path is re-checked on every call so only files inside the department folder open."""
    base = (data_path(cfg) / dept).resolve()
    p = (base / name).resolve()
    if base not in p.parents or not p.is_file():
        st.error("That file could not be found.")
        return
    data = p.read_bytes()
    st.markdown(f"**{html.escape(p.name)}** &nbsp;&middot;&nbsp; {html.escape(dept)}", unsafe_allow_html=True)
    st.download_button("Download", data, file_name=p.name, icon=":material/download:", on_click="ignore")
    suffix = p.suffix.lower()
    if suffix == ".pdf":
        try:
            st.pdf(data, height=620)
        except Exception:  # viewer package missing: show the extracted text instead
            st.caption("The PDF viewer is not installed, so the text is shown instead.")
            for i, page in enumerate(PdfReader(io.BytesIO(data)).pages, 1):
                st.markdown(f"**Page {i}**")
                st.text(page.extract_text())
    elif suffix == ".md":
        st.markdown(data.decode("utf-8", errors="replace"))
    else:
        st.text(data.decode("utf-8", errors="replace"))


@st.dialog("Delete documents")
def confirm_delete(dept, names):
    st.write(f"This permanently deletes {len(names)} file(s) from **{dept}** and updates the search index. This cannot be undone.")
    for n in names:
        st.markdown(f"- {n}")
    c1, c2 = st.columns(2)
    if c1.button("Delete", type="primary"):
        base = (data_path(cfg) / dept).resolve()
        removed = 0
        for n in names:
            p = (base / n).resolve()
            if base in p.parents and p.is_file():
                p.unlink()
                removed += 1
        with st.spinner("Updating the index..."):
            ingest.build_index(cfg)
        ss.index_ready = ingest.index_exists(cfg)
        ss.flash = f"Deleted {removed} file(s) from {dept} and updated the index."
        st.rerun()
    if c2.button("Cancel"):
        st.rerun()


def admin_page():
    topbar("Documents & access", "Add documents, control who can read what, manage accounts")
    if ss.get("flash"):
        st.success(ss.pop("flash"))
    t_docs, t_access, t_users = st.tabs(["Documents", "Access by role", "Users"])
    depts = discover_departments(cfg)

    with t_docs:
        st.markdown("### Current documents")
        st.caption("Open a department, then click a file to read it. To remove files, pick them below and press Delete.")
        for d in depts:
            folder = data_path(cfg) / d
            files = sorted(f.relative_to(folder).as_posix() for f in folder.rglob("*") if f.is_file())
            with st.expander(f"{d}  ({len(files)} files)"):
                if files:
                    with st.container(key=f"files_{d}"):
                        for f in files:
                            if st.button(f, key=f"open_{d}_{f}", icon=":material/description:"):
                                open_document(d, f)
                    picked = st.multiselect("Select files to delete", files, key=f"pick_{d}", placeholder="Choose files to delete")
                    if st.button("Delete selected", key=f"del_{d}", disabled=not picked, icon=":material/delete:"):
                        confirm_delete(d, picked)
                else:
                    st.caption("This department is empty.")
                    if st.button("Remove empty department", key=f"rm_{d}"):
                        folder.rmdir()
                        msg = f"Removed department {d}."
                        if d in override_roles() and d not in base_roles():
                            if any(u["role"] == d for u in load_users()):
                                msg += f" The {d} role was kept because users still have it."
                            else:
                                delete_override(d)
                                msg += f" The {d} role was removed too."
                        ss.flash = msg
                        st.rerun()

        st.markdown("### Add documents")
        choice = st.selectbox("Department", depts + ["+ New department"])
        target = choice
        if choice == "+ New department":
            raw = st.text_input("New department name", placeholder="e.g. legal")
            target = re.sub(r"[^a-z0-9_]", "", raw.strip().lower().replace(" ", "_"))
        files = st.file_uploader("Files (PDF, Markdown or text)", type=["pdf", "md", "txt"],
                                 accept_multiple_files=True)
        c1, c2, _ = st.columns([1.7, 1.1, 1.2])
        if c1.button("Save and update index", type="primary"):
            if not target or not files:
                st.warning("Pick a department and choose at least one file.")
            else:
                folder = data_path(cfg) / target
                folder.mkdir(exist_ok=True)
                for f in files:
                    (folder / f.name).write_bytes(f.getbuffer())
                with st.spinner("Reading and indexing documents..."):
                    counts = ingest.build_index(cfg)
                ss.index_ready = True
                if choice == "+ New department":
                    if target not in cfg["roles"]:
                        save_overrides({target: ["general", target]})
                    ss.flash = (f"Saved {len(files)} file(s) to the new department {target}, re-indexed, and created a "
                                f"'{target}' role that can read general and {target}. Change it in 'Access by role'.")
                    st.rerun()
                st.success(f"Saved {len(files)} file(s) to {target} and re-indexed.")
        if c2.button("Re-index all"):
            with st.spinner("Re-indexing..."):
                counts = ingest.build_index(cfg)
            ss.index_ready = True
            st.success("Done: " + ", ".join(f"{k} ({v} chunks)" for k, v in counts.items()))

    with t_access:
        st.markdown("### Who can read which department")
        st.caption("C-level always sees everything. Changes apply the next time that person asks a question.")
        with st.form("access"):
            picks = {}
            for role, wanted in cfg["roles"].items():
                if "*" in wanted:
                    continue
                picks[role] = st.multiselect(role, depts, default=[d for d in wanted if d in depts])
            if st.form_submit_button("Save access", type="primary"):
                save_overrides(picks)
                ss.flash = "Access updated."
                st.rerun()

        st.markdown("### Add a role")
        with st.form("addrole", clear_on_submit=True):
            rn = st.text_input("Role name", placeholder="e.g. legal")
            rd = st.multiselect("Departments it can read", depts, default=["general"] if "general" in depts else [])
            if st.form_submit_button("Add role", type="primary"):
                name = re.sub(r"[^a-z0-9_]", "", rn.strip().lower().replace(" ", "_"))
                if not name:
                    st.warning("Enter a role name.")
                elif name in cfg["roles"]:
                    st.warning(f"The role '{name}' already exists.")
                else:
                    save_overrides({name: rd})
                    ss.flash = f"Added the role '{name}'."
                    st.rerun()
        removable = [r for r in override_roles() if r not in base_roles()]
        if removable:
            st.markdown("### Delete a role")
            st.caption("Only roles created here can be deleted, and only when nobody has them.")
            with st.form("delrole"):
                rr = st.selectbox("Role", removable)
                if st.form_submit_button("Delete role"):
                    if any(u["role"] == rr for u in load_users()):
                        st.warning(f"Some users still have the role '{rr}'. Change their role first.")
                    else:
                        delete_override(rr)
                        ss.flash = f"Deleted the role '{rr}'."
                        st.rerun()

    with t_users:
        st.markdown("### Accounts")
        users = load_users()
        st.dataframe(
            [{"Username": u["username"], "Name": u["name"], "Role": u["role"]} for u in users],
            hide_index=True,
        )
        st.markdown("### Add or update a user")
        with st.form("adduser", clear_on_submit=True):
            c1, c2 = st.columns(2)
            nu = c1.text_input("Username")
            nn = c2.text_input("Full name")
            nr = c1.selectbox("Role", list(cfg["roles"]))
            npw = c2.text_input("Password", type="password")
            if st.form_submit_button("Save user", type="primary"):
                nu = nu.strip().lower()
                old = next((u for u in users if u["username"] == nu), None)
                if not (nu and nn and (npw or old)):
                    st.warning("Fill in every field. A password is only optional when updating an existing user.")
                else:
                    rest = [u for u in users if u["username"] != nu]
                    rest.append({"username": nu, "name": nn.strip(), "role": nr,
                                 "password": hash_password(npw) if npw else old["password"]})
                    save_users(rest)
                    st.success(f"Saved {nu}.")
                    st.rerun()


if page == "Documents & access":
    admin_page()
    st.stop()

# ----------------------------------------------------------------- chat screen
if not ss.get("index_ready"):
    ss.index_ready = ingest.index_exists(cfg)
if not ss.index_ready:
    topbar(ASSISTANT, ui["tagline"])
    st.markdown("### The document index has not been built yet")
    if is_admin:
        st.write("This reads every file in the data folder and prepares it for search. "
                 "The first run downloads a small embedding model, so it can take a minute or two.")
        if st.button("Build index now", type="primary"):
            with st.spinner("Reading and indexing documents..."):
                ingest.build_index(cfg)
            ss.index_ready = True
            st.rerun()
    else:
        st.write("Ask someone with C-level access to build it. Once that is done, this page will work.")
    st.stop()

typed = st.chat_input("Ask about a policy, a process, a number... (English, Hinglish or Hindi)")
prompt = ss.pop("pending", None) or typed

if ss.messages or prompt:
    topbar(ASSISTANT, ui["tagline"])

if not ss.messages and not prompt:
    st.markdown(
        f"<div class='welcome'><div class='logo'>{html.escape(COMPANY[:1])}</div>"
        f"<h1>Hi {html.escape(first)}, what are you looking for?</h1>"
        "<p>Ask in English, Hinglish or Hindi. I search the documents your role can access and show where each answer comes from.</p></div>",
        unsafe_allow_html=True,
    )
    if not api_key:
        st.error(NO_KEY_MSG)
    ideas = [(d, SUGGESTIONS[d][i]) for i in range(3) for d in allowed if d in SUGGESTIONS and i < len(SUGGESTIONS[d])][:4]
    if ideas:
        with st.container(key="suggest"):
            cols = st.columns(2)
            for i, (d, q) in enumerate(ideas):
                with cols[i % 2]:
                    st.markdown(f"<div class='sug-dept'>{html.escape(d)}</div>", unsafe_allow_html=True)
                    st.button(q, key=f"s{i}", on_click=use_suggestion, args=(q,))


def show_sources(sources):
    for s_ in sources:
        page_txt = f" &middot; page {s_['page']}" if s_["page"] else ""
        e = html.escape
        st.markdown(
            f"<div class='source'><div class='head'>[{s_['n']}] {e(s_['source'])}</div>"
            f"<div class='meta'>{e(s_['department'])}{page_txt}</div>"
            f"<div class='snip'><span class='ctx'>{e(s_['before'])}</span> <mark>{e(s_['best'])}</mark> "
            f"<span class='ctx'>{e(s_['after'])}</span></div></div>",
            unsafe_allow_html=True,
        )


def source_pills(sources):
    seen, out = set(), ""
    for s in sources:
        key = (s["source"], s["page"])
        if key in seen:
            continue
        seen.add(key)
        label = s["source"] + (f", p.{s['page']}" if s["page"] else "")
        out += f"<span class='src-pill'>{html.escape(label)}</span>"
    return f"<div class='src-row'><span class='src-label'>Sources</span>{out}</div>" if out else ""


USER_AV, BOT_AV = "user", "assistant"

for m in ss.messages:
    with st.chat_message(m["role"], avatar=USER_AV if m["role"] == "user" else BOT_AV):
        st.markdown(render(m["content"]) if m["role"] == "assistant" else m["content"],
                    unsafe_allow_html=m["role"] == "assistant")
        if m.get("sources"):
            st.markdown(source_pills(m["sources"]), unsafe_allow_html=True)
            with st.expander("View source passages"):
                show_sources(m["sources"])

def live(text):
    """Streaming view: hide citation markers until the answer is complete, so numbers do not jump around."""
    t = llm.normalize_citations(text)
    t = re.sub(r"\[\d+\]", "", t)
    t = re.sub(r"\[[\d,\s]*$", "", t)
    return render(t) + " \u258c"


if prompt:
    if not api_key:
        st.error(NO_KEY_MSG)
        st.stop()

    with st.chat_message("user", avatar=USER_AV):
        st.markdown(prompt)

    with st.chat_message("assistant", avatar=BOT_AV):
        slot = st.empty()
        try:
            slot.markdown("<span class='thinking'>Searching your documents...</span>", unsafe_allow_html=True)
            docs, lang, eng = pipeline.retrieve(cfg, prompt, ss.messages, allowed, api_key)
            if docs:
                slot.markdown("<span class='thinking'>Reading the matching passages...</span>", unsafe_allow_html=True)
                acc, last = "", 0.0
                for piece in llm.answer_stream(prompt, ss.messages, docs, user, api_key, model, ui, lang):
                    acc += piece
                    now = time.monotonic()
                    if now - last > 0.12:  # redraw a few times a second, not on every token
                        slot.markdown(live(acc), unsafe_allow_html=True)
                        last = now
                reply = acc
                bad = llm.ungrounded_numbers(reply, docs, prompt)
                if bad:  # a figure that is in no source passage: ask for a corrected answer
                    slot.markdown("<span class='thinking'>Double-checking the figures...</span>", unsafe_allow_html=True)
                    try:
                        fixed = llm.answer_strict(prompt, ss.messages, docs, user, api_key, model, ui, lang, bad)
                        if isinstance(fixed, str) and fixed.strip():
                            reply = fixed
                    except Exception:
                        pass  # keep the original answer if the second attempt fails
            else:
                reply = llm.no_answer_message(prompt, lang)
        except Exception as e:
            st.error(f"Could not get an answer. {e}")
            st.stop()

        reply, order = llm.renumber(reply, len(docs))
        plain = re.sub(r"\[\d+\]", "", reply)
        sources = []
        for n, orig in enumerate(order, 1):
            d = docs[orig - 1]
            before, best, after = llm.best_snippet(d.page_content, plain, eng)
            sources.append({
                "n": n,
                "source": d.metadata["source"],
                "department": d.metadata["department"],
                "page": d.metadata.get("page", 0),
                "before": before, "best": best, "after": after,
            })
        slot.markdown(render(reply), unsafe_allow_html=True)
        if sources:
            st.markdown(source_pills(sources), unsafe_allow_html=True)
            with st.expander("View source passages"):
                show_sources(sources)

    ss.messages.append({"role": "user", "content": prompt})
    ss.messages.append({"role": "assistant", "content": reply, "sources": sources})
