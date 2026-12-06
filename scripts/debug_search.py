"""Shows exactly what the search finds for a question.

    python scripts/debug_search.py "kaunsi programming language ka upyog hota hai" rohan

Prints the detected language, the English search query, and every passage that would be sent to the model,
with its vector similarity score. Use it whenever an answer says "not found" and you think it should not.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src import ingest, pipeline  # noqa: E402
from src.config import allowed_departments, get_groq_key, load_config  # noqa: E402

if len(sys.argv) < 2:
    sys.exit('Usage: python scripts/debug_search.py "your question" [role]')
question, role = sys.argv[1], (sys.argv[2] if len(sys.argv) > 2 else "clevel")
cfg, key = load_config(), get_groq_key()
allowed = allowed_departments(cfg, role)
docs, lang, eng = pipeline.retrieve(cfg, question, [], allowed, key)

print(f"role: {role}   can read: {', '.join(allowed)}")
print(f"language: {lang}   english query: {eng or '(not rewritten)'}")
print(f"cutoff (min_score): {cfg['retrieval'].get('min_score')}   passages sent to the model: {len(docs)}\n")
for i, d in enumerate(docs, 1):
    m = d.metadata
    print(f"[{i}] {m['department']}/{m['source']} p.{m.get('page', 0)}")
    print("    " + " ".join(d.page_content.split())[:170] + "...")

q = (eng or question).split(" ")
flt = {"department": allowed[0]} if len(allowed) == 1 else {"department": {"$in": allowed}}
print("\nTop vector scores for the search text:")
for d, s in ingest.get_db(cfg).similarity_search_with_relevance_scores(eng or question, k=8, filter=flt):
    print(f"  {s:5.2f}  {d.metadata['department']}/{d.metadata['source']}")
