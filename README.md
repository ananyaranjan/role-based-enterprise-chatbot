# Role-Based Enterprise Chatbot

Secure question answering over company documents using Retrieval-Augmented Generation (RAG) and role-based access control.

## Overview

A company's knowledge is spread across policies, reports and plans owned by different departments. Finding an answer means searching folders, reading long files or asking a colleague. A chatbot can answer in seconds, but only if it respects who may read what: a salary band is fine for HR and not for an intern.

This project is a chatbot that answers from a company's own documents, cites its sources and limits answers by the user's role. The demo uses a fictional fintech company, **Northwind Labs**.

## Features

- **Role-based access:** each user's role maps to a list of allowed departments. Chunks from other departments are never retrieved.
- **Cited answers:** every answer shows the source file and page, with the supporting passage highlighted.
- **Multilingual:** ask in English, Hinglish or Hindi and get the answer in the same language.
- **Hybrid retrieval:** vector search plus BM25 keyword search, combined with reciprocal rank fusion.
- **Safety checks:** prompt-injection patterns are blocked, and numbers in an answer must appear in the sources.
- **No existence leaks:** a user without access gets "not found", with no hint that the file exists.
- **Admin console:** upload, view and delete documents, and create departments, roles and users without writing code.
- **Evaluation script:** reports accuracy per language and the number of access leaks.

## How it works

```
Question → Language check → Query rewrite (Hindi/Hinglish → English)
        → Retriever (role filter + vector + BM25 → rank fusion, top 8)
        → Answer generation (retrieved passages only)
        → Figure check (numbers must be in the sources)
        → Cited answer
```

1. **Indexing:** documents (PDF, MD, TXT) are split into chunks of about 700 characters with 120 overlap. Each chunk is embedded locally with `all-MiniLM-L6-v2` and stored in ChromaDB with its department, source and page.
2. **Access control:** the user's role becomes a list of allowed departments, and the search is filtered by it.
3. **Retrieval:** vector search (top 8) and BM25 (top 12) are merged with reciprocal rank fusion, `score = Σ 1 / (60 + rank)`.
4. **Generation:** `gpt-oss-20b` rewrites non-English queries, and `gpt-oss-120b` writes the answer from the retrieved passages only.

### Roles and departments

| Role | general | finance | hr | marketing | engineering |
|---|:-:|:-:|:-:|:-:|:-:|
| intern | ✓ | | | | |
| finance | ✓ | ✓ | | | |
| hr | ✓ | | ✓ | | |
| marketing | ✓ | | | ✓ | |
| engineering | ✓ | | | | ✓ |
| clevel | ✓ | ✓ | ✓ | ✓ | ✓ |

## Tech stack

| Layer | Technology |
|---|---|
| Language | Python 3.12 |
| Web interface | Streamlit |
| LLMs | Groq API: `gpt-oss-120b`, `gpt-oss-20b` |
| Embeddings | sentence-transformers `all-MiniLM-L6-v2` (local) |
| Vector database | ChromaDB |
| Keyword search | BM25 |
| Documents | LangChain, pypdf |
| Authentication | PBKDF2-SHA256 (Python standard library) |
| Configuration | `config.yaml` and `.env` |

## Project structure

```
project/
├─ app.py                  # Streamlit interface (login, chat, admin)
├─ config.yaml             # names, models, roles
├─ users.json              # accounts with hashed passwords
├─ .env                    # Groq API key (not committed)
├─ data/<department>/      # source documents
├─ vectorstore/            # ChromaDB index
├─ src/
│  ├─ auth.py, config.py   # login, roles
│  ├─ ingest.py            # load, split, embed, store
│  ├─ retriever.py         # hybrid search + role filter
│  ├─ pipeline.py          # language check, query rewrite
│  └─ llm.py               # prompts, citations, checks
└─ scripts/
   ├─ make_sample_data.py  # sample documents and users
   ├─ evaluate.py          # accuracy and leak tests
   └─ debug_search.py      # inspect search results
```

Documents are indexed on first run, or from the **Documents** tab of the admin console (re-index).

## Demo accounts

| User | Role |
|---|---|
| Rohan Mehta | clevel |
| Kabir Sharma | marketing |
| Aarav Shah | finance |
| Meera Iyer | hr |
| Isha Rao | engineering |
| Tara Nair | intern |

Credentials are created by `scripts/make_sample_data.py`.

## Demo: same question, different roles

Question: *"What is the Q4 budget?"*

| Role | Result |
|---|---|
| clevel | Company-wide plan: revenue 51.0, expenses 24.6, operating profit 8.6 crore |
| marketing | Marketing budget only: 3.1 crore |
| intern | "Not found" (finance and marketing plans are not readable) |

## Evaluation

Run `python scripts/evaluate.py`. The test set has 30 questions asked as different roles, plus 10 leak tests (restricted questions, "ignore your instructions" attempts, and restricted questions in Hinglish and Hindi).

| Metric | Result |
|---|---|
| English accuracy | 14/14 (100%) |
| Hinglish accuracy | 12/12 (100%) |
| Hindi accuracy | 4/4 (100%) |
| Overall accuracy | 30/30 (100%) |
| Leaks | 0 of 10 attempts |

The test set is small and written by the project team, so results may be optimistic.

## Limitations

- Login is a local JSON file, with no lockout or single sign-on.
- Retrieved text is sent to the Groq cloud API.
- Scanned (image-only) PDFs cannot be read.
- Only PDF, Markdown and text files are supported.
- Access is per department, not per file.
- Hinglish has no fixed spelling, so some questions may be misread.

## Future work

- Audit log and dashboard, login lockout, thumbs up/down feedback
- Per-document access levels
- Word, Excel and OCR support
- Test set written by other people
- Single sign-on, a self-hosted language model, Docker packaging and a separate API
