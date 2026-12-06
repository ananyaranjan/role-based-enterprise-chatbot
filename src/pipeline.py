"""Question -> relevant passages. Shared by the web app and the evaluation script."""
import re

from . import llm, retriever

_FOLLOW = re.compile(r"^\s*(and|also|what about|how about|same for|for|in|aur|or)\b", re.I)
_PRON = re.compile(r"\b(it|its|that|those|this|they|them|their|uska|uski|uske|iska|iski|iske|unka|unki|unke|wahi|isme|usme|isse|usse)\b", re.I)


def is_followup(question: str) -> bool:
    """True only for messages that clearly depend on the previous one ("and for Marketing?", "aur uska budget?")."""
    words = question.split()
    return len(words) <= 2 or (len(words) < 8 and bool(_FOLLOW.search(question) or _PRON.search(question)))


def retrieve(cfg, question, history, allowed, api_key):
    """Returns (docs, language, english_query).

    English questions are searched as typed (short follow-ups are also searched together with the previous
    question). Hindi and Hinglish questions are first rewritten into an English query, because the
    documents and the search model are English. The department filter applies to every search, whatever
    the language, so access control does not depend on the question's language.
    """
    lang = llm.detect_language(question)
    if llm.is_injection(question):
        return [], lang, ""
    prev = [m["content"] for m in history if m["role"] == "user"]
    queries, eng = [question], ""
    if lang != "english":
        res = llm.to_english_query(question, prev[-1] if prev and is_followup(question) else None, api_key,
                                   cfg["models"].get("rewrite") or cfg["models"]["chat"])
        main, kw = res if isinstance(res, tuple) else (res, "")
        eng = (main + " " + kw).strip()
        queries = [main] + ([main + " " + kw] if kw else []) + [question]
    elif prev and is_followup(question):
        queries.append(prev[-1] + " " + question)

    docs, seen = [], set()
    for q in queries:
        for d in retriever.search(cfg, q, allowed):
            key = (d.metadata["source"], d.metadata.get("page", 0), d.page_content)
            if key not in seen:
                seen.add(key)
                docs.append(d)
    return docs[: cfg["retrieval"]["top_k"] + 3], lang, eng
