# Personalized AI Tutor

A local, document-grounded personalized learning application built with Python and Streamlit.

The tutor uses:

- **Streamlit** for the web interface
- **Ollama** for local chat and embedding models
- **ChromaDB** for persistent vector storage and retrieval
- **SQLite** for learner profiles and practice attempts
- **RAG** for document-grounded explanations, hints, practice questions, and answer evaluation

The application is designed for local development and demonstration. It is not production authentication or production data storage.

---

## Features

### Learner profile

- Demo login
- Learner name, age, grade/level, and learning goal
- SQLite profile creation and update
- Profile loaded by signed-in username

### Document learning

- Upload PDF, DOCX, XLSX, XLS, or ZIP files
- ZIP archives can contain supported PDF, DOCX, and Excel files
- Extract text from:
  - PDF pages
  - DOCX paragraphs and tables
  - Excel sheets and rows
- Split text into overlapping chunks
- Generate Ollama embeddings
- Store chunks and source metadata in persistent ChromaDB
- Retrieve relevant chunks for a learner prompt

### AI tutoring

- Explain a subject/topic using retrieved document context
- Generate one example and key points
- Answer a learner hint/explanation request
- Display source document and chunk references
- Stream local Ollama responses

### Practice and evaluation

- Generate three practice items:
  - Foundational/concept question
  - Applied understanding question
  - Coding/problem-solving or applied scenario question
- Generate reference answers
- Submit three student answers
- Evaluate answers with a local Ollama model
- Return:
  - Score from 0 to 100
  - Feedback
  - Strengths
  - Areas to improve
- Save attempts to SQLite

### Progress

- Average score
- Practice attempt count
- Topic average score chart
- Attempt history table
- Weakest and strongest topic identification
- AI-generated next-topic recommendation

---

## Project structure

```text
ai_tuitor_project/
├── main.py                 # Streamlit UI, login, learning, practice, progress
├── rag.py                  # Document extraction, chunking, embeddings, RAG
├── learning_db.py          # SQLite profile and attempt helpers
├── learning.db             # Existing local SQLite database
├── chroma_db/              # Existing persistent ChromaDB data
├── .streamlit/
│   └── secrets.toml        # Local demo credentials; should not be committed
├── requirements.txt        # Python dependencies
├── HLD_AI_Tutor.md         # High-level design document
├── RanjanKumarSingh_AI_Tutor.docx
└── README.md
```

`tools.py` currently exists but is empty.

---

## Requirements

### Software

- Windows 10/11 recommended for these setup instructions
- Python 3.13 or a compatible Python 3.x version
- Ollama installed and running locally
- Internet access only for initial package/model installation
- A local browser for Streamlit

### Python packages

The current `requirements.txt` includes:

- `ollama`
- `streamlit==1.49.1`
- `chromadb`
- `python-docx`
- `pypdf`
- `openpyxl`
- `xlrd`
- `pyarrow==25.0.1`

`pandas` is imported directly by the application and is installed by Streamlit as a dependency in the current environment. For a clean or reproducible installation, adding `pandas` explicitly to `requirements.txt` is recommended.

The current requirements are not fully pinned. A future GitHub release should use a lock file or fully pinned dependency versions.

---

## Installation

Open PowerShell in the project directory.

### 1. Create a virtual environment

```powershell
py -3 -m venv .venv
```

### 2. Activate it

PowerShell:

```powershell
.venv\Scripts\Activate.ps1
```

Command Prompt:

```cmd
.venv\Scripts\activate.bat
```

If PowerShell blocks script execution, either use Command Prompt or temporarily allow local scripts:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
```

### 3. Install dependencies

```powershell
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

If `pandas` is missing after installation:

```powershell
python -m pip install pandas
```

### 4. Install and start Ollama

Install Ollama from the official Ollama website, then verify it:

```powershell
ollama --version
ollama list
```

Pull the required embedding model:

```powershell
ollama pull nomic-embed-text
```

Pull at least one chat model:

```powershell
ollama pull qwen2.5:0.5b
```

Optional larger models:

```powershell
ollama pull qwen2.5:1.5b
ollama pull qwen3:4b
```

The application model selector currently offers:

- `qwen2.5:0.5b`
- `qwen2.5:1.5b`
- `qwen3:4b`

The default selector is `qwen3:4b`, so pull that model if you want the default selection to work immediately.

---

## Demo authentication configuration

The application reads local demo credentials from:

```text
.streamlit/secrets.toml
```

Create that file and use this format:

```toml
[demo_auth]
username = "your_demo_user"
password = "change_this_password"
```

Do not commit real credentials.

The current `.gitignore` excludes `.streamlit/secrets.toml`, but a manual folder upload or an incorrectly configured Git repository could still expose it.

If the secrets file is missing or malformed, the application currently falls back to hardcoded demo credentials:

- Username: `demo`
- Password: `demo`

This fallback exists only for local demonstration. It is not secure authentication.

For GitHub submission:

- Keep the real local secrets file out of Git.
- Commit only an example file such as `.streamlit/secrets.toml.example`.
- Rotate any password that has ever been shared or committed.

---

## Running the application

With the virtual environment activated:

```powershell
python -m streamlit run main.py
```

Or explicitly use the project environment:

```powershell
.venv\Scripts\python.exe -m streamlit run main.py
```

Open the URL shown by Streamlit, usually:

```text
http://localhost:8501
```

Sign in with the credentials from `.streamlit/secrets.toml`, or use the fallback `demo` / `demo` only when no valid secrets file is available.

---

## First-use workflow

1. Start Ollama.
2. Start Streamlit.
3. Sign in.
4. Open the **Profile** tab.
5. Enter name, age, grade/level, and learning goal.
6. Save the profile.
7. In the sidebar, upload:
   - PDF
   - DOCX
   - XLSX
   - XLS
   - ZIP containing supported files
8. Click **Index document**.
9. Open **Learn**.
10. Enter a subject and topic.
11. Click **Explain concept**.
12. Open **Practice**.
13. Enter a subject/topic and generate practice items.
14. Answer all three items and submit.
15. Open **Progress** to review averages, topic scores, and attempts.

---

## Data storage

### SQLite

`learning_db.py` uses:

```text
learning.db
```

Tables:

- `learners`
- `attempts`

Stored learner data includes:

- Username
- Name
- Age
- Grade/level
- Learning goal
- Updated timestamp

Stored attempt data includes:

- Username
- Subject
- Topic
- Question
- Student answer
- Score
- Feedback
- Created timestamp

The existing `learning.db` may contain real learner data. Do not publish it publicly without removing or anonymizing the data.

### ChromaDB

`rag.py` uses:

```text
chroma_db/
```

The collection name is:

```text
policy_documents
```

The collection stores:

- Chunk text
- Source filename
- Chunk number
- Document hash
- Ollama embedding vectors

The existing `chroma_db/` may contain indexed document content. Do not publish it publicly without confirming that the source documents are safe to share.

### Ollama

Ollama runs as a local service. The application uses:

- `nomic-embed-text` for embeddings
- A selectable Qwen model for chat, explanation, practice generation, evaluation, and recommendations

The current Ollama host is the Python client's default local host. A custom Ollama host is not currently configured through an application setting.

---

## Supported document formats

### Direct upload

- `.pdf`
- `.docx`
- `.xlsx`
- `.xls`
- `.zip`

### ZIP members

ZIP members are processed in memory.

Supported:

- `.pdf`
- `.docx`
- `.xlsx`
- `.xls`

Unsupported members are reported and skipped.

Current limits:

- Maximum individual supported ZIP member: 50 MB
- Maximum total ZIP member size: 200 MB

Direct uploads do not currently have an explicit application-level size limit beyond Streamlit/runtime behavior.

---

## RAG pipeline

1. Upload a document.
2. Extract text:
   - PDF: page text
   - DOCX: paragraphs and tables
   - Excel: sheet name, headers, and rows
3. Chunk text into approximately 1000 characters.
4. Use 150-character overlap between chunks.
5. Generate embeddings with `nomic-embed-text`.
6. Store chunks and metadata in ChromaDB.
7. Embed the learner prompt.
8. Query nearest ChromaDB chunks.
9. Insert retrieved chunks into the Ollama prompt.
10. Generate a source-grounded response.

The application uses cosine similarity metadata for the ChromaDB collection.

---

## Model configuration

The model selector is in the Streamlit sidebar.

Current options:

- `qwen2.5:0.5b`
- `qwen2.5:1.5b`
- `qwen3:4b`

Practice JSON generation automatically uses `qwen2.5:1.5b` when the selected model is `qwen2.5:0.5b`, because structured practice output is expected to be more reliable on the larger model.

The application limits:

- Context: 2048 tokens
- Generated output: up to 160 tokens
- Temperature: 0.2
- Ollama keep-alive: 30 minutes

These limits are currently hardcoded.

---

## Error handling and known limitations

### Authentication

- Demo authentication is shared credentials, not user accounts.
- No password hashing, account creation, password reset, rate limiting, or session expiry.
- The fallback credentials are hardcoded.
- Replace demo authentication before production use.

### Data

- SQLite and ChromaDB are local files.
- No encryption at rest.
- No managed database.
- No backup/restore workflow.
- Existing `learning.db` may contain PII.
- Existing `chroma_db/` may contain document content.

### Document processing

- Scanned PDFs are not OCR-processed.
- PDF extraction only reads embedded text.
- Invalid or corrupt files may raise parser-specific exceptions.
- Direct upload size limits are not explicit in application code.
- ZIP processing is synchronous.
- Large documents can block the Streamlit UI.

### RAG

- Retrieval is semantic, not guaranteed to select the correct chunk.
- Source-grounded responses still depend on model behavior.
- Document text can contain prompt-injection instructions.
- No formal RAG evaluation suite.

### AI output

- Model output is assistive, not authoritative.
- Practice generation uses JSON parsing/recovery but does not have a complete strict schema validator.
- Evaluation scores should be reviewed for high-stakes use.
- `NaN` or other non-finite model-produced scores should be rejected by a future strict validator.
- Ollama connection failures may terminate the script instead of displaying a recoverable error.

### Streamlit

- `use_container_width=True` currently produces a deprecation warning in Streamlit 1.49.1.
- Future Streamlit versions may require `width='stretch'` or `width='content'`.
- The current UI has no formal automated browser test.

### Repository

- No test suite currently exists.
- No CI workflow currently exists.
- No README or license currently existed before this file was added.
- The current requirements are not fully pinned.
- The project has no `.git` repository in the current workspace.

---

## GitHub submission checklist

Before publishing:

- [ ] Initialize Git or connect to an existing repository.
- [ ] Confirm `.gitignore` excludes:
  - `.venv/`
  - `.streamlit/secrets.toml`
  - `learning.db`
  - `chroma_db/`
  - `__pycache__/`
  - temporary Word files
- [ ] Remove or anonymize any real learner data from `learning.db`.
- [ ] Remove or replace any private indexed documents in `chroma_db/`.
- [ ] Rotate any password that has been shared or committed.
- [ ] Add a license.
- [ ] Add a `.streamlit/secrets.toml.example`.
- [ ] Add tests.
- [ ] Add CI.
- [ ] Pin dependencies or provide a lock file.
- [ ] Add `pandas` explicitly to requirements.
- [ ] Document supported Python versions.
- [ ] Verify clean installation on a new virtual environment.
- [ ] Verify Ollama model pulls.
- [ ] Verify startup with `python -m streamlit run main.py`.
- [ ] Verify document upload and RAG retrieval.
- [ ] Verify practice generation/evaluation.
- [ ] Verify SQLite profile/attempt persistence.
- [ ] Review the repository with `git status` and `git diff`.

---

## Security note

This project is a local learning demonstration.

Do not use the demo login for sensitive learner data or production access.

Do not commit:

- `.streamlit/secrets.toml`
- Real passwords
- API keys
- Learner PII
- Private documents
- Private ChromaDB exports
- Real SQLite databases containing learner data

For production use, replace demo authentication with OIDC/SSO or secure account authentication, encrypt PII, use managed storage, add audit logging, add rate limiting, add strict input/output validation, and perform formal security and AI evaluation testing.

---

## High-level design

See [HLD_AI_Tutor.md](HLD_AI_Tutor.md) for the current architecture and functional mapping.

---

## Troubleshooting

### `ModuleNotFoundError: chromadb`

The active Python interpreter does not have ChromaDB installed.

Use the project virtual environment:

```powershell
.venv\Scripts\python.exe -m streamlit run main.py
```

Or activate `.venv` and reinstall requirements.

### Ollama connection error

Verify Ollama is running:

```powershell
ollama list
```

Then verify the required model:

```powershell
ollama pull nomic-embed-text
ollama pull qwen2.5:0.5b
```

### No document context

Upload and index learning material before:

- Explaining a concept
- Requesting a hint
- Generating practice

The sidebar displays the current indexed chunk count.

### Invalid or empty document

The document may:

- Be corrupt
- Have no extractable text
- Be a scanned PDF without OCR
- Use an unsupported Excel format
- Have no supported files inside ZIP

### Practice JSON error

Select `qwen2.5:1.5b` or `qwen3:4b` and retry.

The 0.5B model is automatically replaced with 1.5B for practice JSON generation, but model output can still be malformed.

### Streamlit deprecation warning

The current code uses `use_container_width=True`.

The warning recommends:

- `width='stretch'` for full-width widgets
- `width='content'` for content-width widgets

Future Streamlit versions may remove `use_container_width`.
