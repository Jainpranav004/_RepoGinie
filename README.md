# RepoGinie

Ask questions about a GitHub repository and trace the answers back to its source code. RepoGinie uses retrieval-augmented generation (RAG) to find relevant code snippets and send them to a language model along with their file paths.

For example, try asking RepoGinie about its own codebase.

> When I click **Analyze Repository**, how does a GitHub file become a searchable vector? Name the functions and files involved.

A good answer should connect the request in `backend/main.py` to `load_repo` in `core/github.py`, `chunk_documents` in `core/chunker.py`, and `index_chunks` in `core/vector_store.py`. You can follow that path in the source to check the explanation.

## How it works

```mermaid
flowchart TD
    UI[Next.js chat] -->|Analyze repository| A[FastAPI /analyze]
    A --> G[Fetch files from GitHub]
    G --> C[Split code and preserve file paths]
    C --> E[Generate embeddings]
    E --> P[(Pinecone)]
    UI -->|Ask a question| Q[FastAPI /answer]
    Q --> R[Retrieve relevant snippets]
    P --> R
    R --> L[Chat model]
    L -->|Markdown answer| UI
```

**Indexing** happens when you analyze a repository. The backend reads the default branch, filters files, and splits their contents into overlapping chunks. Each chunk keeps its owner, repository, branch, and file path. An embedding model converts the text into a vector for similarity search.

**Retrieval** happens for each question. The backend embeds the question using the same embedding configuration and searches Pinecone for related chunks. This lets a question like “Where do we connect to the database?” match relevant code even if the function has a different name.

**Generation** combines the question, retrieved snippets, and file paths in a prompt. The selected chat model produces an answer that the React interface renders as Markdown. Check important claims against the source, especially when a change spans multiple files.

### Snapshot and hybrid search support

These features depend on the revision you run. Check the request schemas at [FastAPI Docs](http://localhost:8000/docs) after starting the backend.

- **Snapshots** — If `/analyze` returns a `snapshot_id`, the chat client passes it to `/answer` so questions target the analyzed version. Reanalyze after changing the repository or embedding configuration.
- **Hybrid search** — When enabled, SQLite FTS5 ranks exact identifiers and file paths with BM25. Reciprocal rank fusion combines these results with Pinecone similarity rankings. This helps with questions such as “Where is `get_embeddings` called?” The keyword index lives in memory, so vector search can still run when that index is unavailable.

## Run locally

Use Python 3.12 and Node.js 22 with npm for the steps below. You'll also need a GitHub token with read access to the target repository, a Pinecone account, and an API key for your model provider.

```bash
git clone https://github.com/Jainpranav004/_RepoGinie.git
cd _RepoGinie
```

### 1. Configure the backend

Create `backend/.env` and replace the placeholders.

```dotenv
GITHUB_TOKEN=your_github_token
PINECONE_API_KEY=your_pinecone_api_key
PINECONE_INDEX_NAME=repoginie-dev
```

> [!WARNING]
> Use a dedicated Pinecone index. The index creation code can delete and recreate an existing index if the embedding dimensions differ. Give each embedding configuration its own index name and restart the backend after changing it.

### 2. Start FastAPI

From the repository root, create a virtual environment.

```bash
cd backend
python -m venv .venv
```

Activate it with the command for your shell.

| Shell | Command |
| --- | --- |
| Windows PowerShell | `.\\.venv\\Scripts\\Activate.ps1` |
| macOS or Linux | `source .venv/bin/activate` |

Then install the dependencies and start the API.

```bash
python -m pip install -r requirements.txt
python -m uvicorn main:app --reload --port 8000
```

Open [the health endpoint](http://localhost:8000/health) to confirm that the server responds. This checks the API process. The first analysis will also exercise GitHub, the embedding provider, and Pinecone.

### 3. Start Next.js

Open a second terminal at the repository root.

```bash
cd frontend
npm ci
npm run dev
```

Open [RepoGinie](http://localhost:3000). The frontend defaults to `http://localhost:8000`. To use a different backend, set `NEXT_PUBLIC_API_URL` in `frontend/.env.local` and restart Next.js.

### 4. Ask your first question

1. Open [the chat page](http://localhost:3000/chat) and select an available model. OpenAI or Gemini can handle both embeddings and chat with one provider key.
2. Enter your provider key, then use `Jainpranav004` as the owner and `_RepoGinie` as the repository name.
3. Select **Analyze Repository** and wait for indexing to finish.
4. Ask **“Which files does the GitHub loader skip, and where are those rules defined?”**
5. Compare the answer with [the GitHub loader](backend/core/github.py). Try a follow-up that names a symbol, such as **“What happens when a file exceeds MAX_FILE_SIZE?”**

## Choosing a provider

The chat model writes answers. The embedding model determines how code and questions are represented for search. Available options depend on the provider configuration in [providers.py](backend/core/providers.py).

| Chat provider | Default embedding provider | Credentials |
| --- | --- | --- |
| OpenAI | OpenAI | OpenAI key |
| Gemini | Gemini | Gemini key |
| Anthropic | OpenAI | Anthropic and OpenAI keys |
| Groq, when enabled | Gemini | Groq and Gemini keys |

If the provider module imports `ChatGroq` and the dependency is missing, run `python -m pip install langchain-groq` in the active backend environment before starting FastAPI.

## API reference

| Method | Endpoint | Purpose |
| --- | --- | --- |
| GET | `/health` | Check that FastAPI is running |
| POST | `/analyze` | Fetch and index a repository, then return the indexed chunk count |
| POST | `/answer` | Retrieve code for a question and return the answer, provider, and model |

Use [Swagger UI](http://localhost:8000/docs) to try the endpoints in order. For snapshot-enabled builds, copy the exact `snapshot_id` from the analysis response into the answer request. Keep the owner, repository, and embedding provider consistent across both calls.

## Code map

| Path | Responsibility |
| --- | --- |
| [frontend/src/app/chat](frontend/src/app/chat) | Repository selection, analysis state, and chat messages |
| [frontend/src/lib/api.ts](frontend/src/lib/api.ts) | Typed HTTP requests to FastAPI |
| [backend/main.py](backend/main.py) | Request validation and API routes |
| [backend/core/github.py](backend/core/github.py) | GitHub API access and file filtering |
| [backend/core/chunker.py](backend/core/chunker.py) | Text splitting and source metadata |
| [backend/core/providers.py](backend/core/providers.py) | LangChain chat and embedding clients |
| [backend/core/vector_store.py](backend/core/vector_store.py) | Pinecone index management, writes, and search |
| [backend/core/qa.py](backend/core/qa.py) | Prompt construction and answer generation |

## Data handling and limits

- The GitHub loader selects up to 200 eligible files and applies a size limit of 200,000 to decoded content. It accepts Python, JavaScript, TypeScript, JSX, TSX, Java, Go, Rust, C, C++, and Markdown files. Configuration files and other excluded formats can leave gaps in an answer.
- Source text goes to the embedding provider. Pinecone stores chunk text and metadata alongside vectors. Retrieved excerpts go to the chat provider. Only analyze code you have permission to share with these services.
- Keep `.env` out of version control. Enter model keys through the app and avoid saving credentials on a shared browser. Provider usage may incur charges.

## Troubleshooting

| Symptom | What to check |
| --- | --- |
| GitHub returns 401 or 403 | Check `GITHUB_TOKEN`, repository permissions, and API rate limits. Restart FastAPI after editing `.env`. |
| Analysis succeeds but chat reports a missing snapshot | Compare the frontend request fields with the backend schemas in `/docs`. Use matching frontend and backend revisions and analyze again. |
| No relevant code is found | Check that the target file passed the loader filters. Retry with a specific function name or path. |
| A provider returns 429 | Check quota and rate limits before retrying. |
| The browser cannot reach the API | Open `/health` directly and verify `NEXT_PUBLIC_API_URL` and the backend port. |
