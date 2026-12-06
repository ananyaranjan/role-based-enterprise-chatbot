# Northwind Desk

A role-aware document assistant. Employees ask questions in plain language; the app
retrieves only from the departments their role allows, sends those passages to a Groq-hosted
LLM, and shows the source files next to the answer.

## Run it

1. Install Python 3.10 to 3.12 and VS Code (enable the `code` command in PATH).
2. From this folder:
   - Windows: double-click `setup.bat`
   - Mac/Linux: `./setup.sh`

   That creates a virtual environment, installs packages, generates the sample documents and
   demo users, and opens the folder in VS Code.
3. In VS Code press **Ctrl+Shift+B** (runs `streamlit run app.py`).
4. Sign in as `rohan` / `clevel@123` and press **Build index now** (the first run downloads a small
   embedding model).
5. Put your Groq API key in a file named `.env` in the project folder (copy `.env.example`):
   `GROQ_API_KEY=gsk_...`  then restart the app. Users never see or type the key.

## Demo accounts

| User   | Role        | Password        | Can read                     |
|--------|-------------|-----------------|------------------------------|
| rohan  | clevel      | clevel@123      | everything                   |
| aarav  | finance     | finance@123     | general + finance            |
| meera  | hr          | hr@123          | general + hr                 |
| kabir  | marketing   | marketing@123   | general + marketing          |
| isha   | engineering | engineering@123 | general + engineering        |
| tara   | intern      | intern@123      | general only                 |

Try asking Tara "What was Q3 revenue?" and then asking Aarav the same thing.

## Hinglish and Hindi

Ask in English, Hinglish (Hindi in Roman letters) or Hindi (Devanagari). The app detects the language, turns
non-English questions into an English search query (small model call), searches as usual, and the answer comes
back in the language you used. Access control is unchanged: the department filter applies to every search.

## Evaluating

`python scripts/evaluate.py` runs 30 accuracy questions (English, Hinglish, Hindi) and 10 leak tests
(restricted questions, prompt-injection attempts) and reports accuracy per language and the number of leaks.

## Customising

- **Rename the company**: `config.yaml` -> `app.company_name`.
- **Add a department**: create `data/legal/`, drop PDFs/md/txt in, add `legal` to the roles that
  should see it in `config.yaml` (clevel gets it automatically), rebuild the index. C-level users
  can also do the first part from the sidebar.
- **Add a role**: add a line under `roles:` in `config.yaml`.
- **Grant a role access to a department**: sign in as rohan -> Documents & access -> Access by role.
- **Delete documents**: Documents & access -> open a department -> pick files -> Delete selected (confirms, then re-indexes).
- **Add a user**: `python scripts/add_user.py` (or the "Add a user" task in VS Code).
- **Use your own documents**: delete the sample files in `data/` and put yours in.

## How access control works

Each chunk is stored with `department` metadata. At query time the user's role is looked up in
`config.yaml`, turned into a list of departments, and passed as a metadata filter to the vector
store (`src/retriever.py`). Chunks from other departments are never retrieved, so they can never
end up in the prompt.

## Layout

```
app.py               Streamlit UI
config.yaml          names, models, roles
src/ingest.py        load -> chunk -> embed -> Chroma
src/retriever.py     role-filtered search
src/llm.py           prompt + Groq call
src/auth.py          password hashing, login
data/<department>/   source documents
```

Note: the demo passwords are for local testing only. Change them before sharing the app.
