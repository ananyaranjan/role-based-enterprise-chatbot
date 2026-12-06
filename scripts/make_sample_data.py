"""Creates sample documents (PDF + text) for every department, plus users.json.

  python scripts/make_sample_data.py           # only creates files that are missing
  python scripts/make_sample_data.py --force   # rewrites the sample files (your own uploads are untouched)
"""
import sys
from pathlib import Path
from xml.sax.saxutils import escape

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from reportlab.lib import colors  # noqa: E402
from reportlab.lib.pagesizes import A4  # noqa: E402
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet  # noqa: E402
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle  # noqa: E402

from sample_docs import DOCS  # noqa: E402
from src.auth import hash_password, load_users, save_users  # noqa: E402
from src.config import ROOT, data_path, load_config  # noqa: E402

FORCE = "--force" in sys.argv
cfg = load_config()
styles = getSampleStyleSheet()
H = ParagraphStyle("h", parent=styles["Heading2"], spaceBefore=12, textColor=colors.HexColor("#14284d"))
BODY = ParagraphStyle("b", parent=styles["BodyText"], leading=15, spaceAfter=4)
BUL = ParagraphStyle("bul", parent=BODY, leftIndent=14, bulletIndent=2)
CELL = ParagraphStyle("c", parent=styles["BodyText"], fontSize=9, leading=11)
CELLB = ParagraphStyle("cb", parent=CELL, fontName="Helvetica-Bold")
WIDTH = A4[0] - 100


def table_lines(rows):
    """Turns a table into self-contained lines so each fact keeps its column label."""
    head, out = rows[0], []
    for r in rows[1:]:
        if len(r) == 2:
            out.append(f"{r[0]}: {r[1]}")
        else:
            out.append(f"{r[0]}: " + "; ".join(f"{h} {v}" for h, v in zip(head[1:], r[1:])))
    return out


def pdf_story(title, sections):
    story = [Paragraph(escape(title), styles["Title"]), Spacer(1, 8)]
    for head, items in sections:
        story.append(Paragraph(escape(head), H))
        for it in items:
            if isinstance(it, str):
                story.append(Paragraph(escape(it), BODY))
            elif it[0] == "bullets":
                story += [Paragraph(escape(x), BUL, bulletText="\u2022") for x in it[1]]
            else:
                story += [Paragraph(escape(x), BUL, bulletText="\u2022") for x in table_lines(it[1])]
                story.append(Spacer(1, 4))
    return story


def write_pdf(path, title, sections):
    SimpleDocTemplate(str(path), pagesize=A4, title=title, leftMargin=50, rightMargin=50).build(pdf_story(title, sections))


def write_txt(path, title, sections):
    lines = [title, "=" * len(title), ""]
    for head, items in sections:
        lines += [head, "-" * len(head)]
        for it in items:
            if isinstance(it, str):
                lines.append(it)
            elif it[0] == "bullets":
                lines += ["- " + x for x in it[1]]
            else:
                lines += ["- " + x for x in table_lines(it[1])]
            lines.append("")
    path.write_text("\n".join(lines), encoding="utf-8")


made = 0
for dept, files in DOCS.items():
    folder = data_path(cfg) / dept
    folder.mkdir(exist_ok=True)
    for fname, title, sections in files:
        target = folder / fname
        if target.exists() and not FORCE:
            continue
        (write_pdf if fname.endswith(".pdf") else write_txt)(target, title, sections)
        made += 1
        print("wrote", target.relative_to(ROOT))
print(f"{made} file(s) written.")

DEMO_USERS = [
    ("rohan", "Rohan Mehta", "clevel"),
    ("aarav", "Aarav Shah", "finance"),
    ("meera", "Meera Iyer", "hr"),
    ("kabir", "Kabir Sharma", "marketing"),
    ("isha", "Isha Rao", "engineering"),
    ("tara", "Tara Nair", "intern"),
]
if not load_users():
    save_users([
        {"username": u, "name": n, "role": r, "password": hash_password(f"{r}@123")}
        for u, n, r in DEMO_USERS
    ])
    print("created users.json with demo accounts")
