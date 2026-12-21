# RepoGinie — Complete Interview Preparation Guide

---

## TABLE OF CONTENTS

1. [What Is This Project?](#1-what-is-this-project)
2. [The Story — How to Explain It to an Interviewer](#2-the-story)
3. [Why I Built This / Motivation](#3-why-i-built-this)
4. [How It's Different From Others](#4-how-its-different)
5. [Tech Stack Deep Dive](#5-tech-stack)
6. [Codebase Overview](#6-codebase-overview)
7. [Basic Questions & Answers](#7-basic-questions)
8. [Intermediate Questions & Answers](#8-intermediate-questions)
9. [Advanced Questions & Answers](#9-advanced-questions)
10. [System Design Questions & Answers](#10-system-design)
11. [Production-Level Questions & Answers](#11-production-level)
12. [What I'd Do Differently / Improvements](#12-improvements)

---

## 1. WHAT IS THIS PROJECT?

**RepoGinie** is an AI-powered tool that lets you have a conversation with any public GitHub repository.

You paste a GitHub URL → it fetches and indexes the code → you ask questions in plain English → it finds the most relevant code chunks and gives you grounded, accurate answers using an LLM (OpenAI / Gemini / Claude).

**One-line pitch:**  
> "It's like ChatGPT, but it reads the actual source code of any GitHub repo and answers questions based on what's really in there — not hallucinations."

**Core Concept: RAG (Retrieval Augmented Generation)**  
Instead of dumping an entire codebase into an LLM (which is impossible — repos are too large), RAG breaks code into chunks, converts them to vectors, stores them in a vector database, and at query time retrieves only the *most relevant* pieces to send to the LLM.

---

## 2. THE STORY

> Use this when the interviewer says "Tell me about your project."

---

**"So I was exploring a new open-source project on GitHub — it had about 200+ files. I wanted to understand the authentication flow, but reading through hundreds of files was taking hours.**

**I thought — LLMs are great at understanding code, why can't I just ask it? But the problem is you can't paste an entire codebase into ChatGPT. Context windows have limits. And even if you could, the LLM would get confused with so much irrelevant noise.**

**So I built RepoGinie. The idea is simple: instead of sending the whole codebase, I break it into small chunks, turn those chunks into vectors (numbers that represent meaning), and store them in a vector database — Pinecone. When you ask a question, I convert your question into a vector too, find the top 6 most similar code chunks using cosine similarity, and then send just those chunks + your question to an LLM like GPT-4 or Gemini.**

**The result? You get accurate, grounded answers because the LLM is working from actual code — not guessing.**

**I built the backend in Python using FastAPI because Python has the best AI/ML ecosystem. The frontend is Next.js — a clean chat interface where you paste a repo URL, configure your API key, and start chatting. The API keys never leave your browser — they're stored in localStorage and only used client-side session by session.**

**The whole system is a real-world RAG pipeline — and that's what makes it interesting. It's not a toy demo, it's an end-to-end AI engineering project."**

---

## 3. WHY I BUILT THIS

- **Real developer pain point** — onboarding into a new codebase takes days. This collapses that to minutes.
- **Learn RAG in depth** — not just conceptually but by building every piece: chunking, embedding, vector storage, retrieval, LLM generation.
- **Multi-provider AI** — wanted to work with OpenAI, Gemini, and Anthropic in one system to understand their differences.
- **Production-like architecture** — not a Jupyter notebook hack, but a proper backend API + frontend + cloud vector DB.

---

## 4. HOW IT'S DIFFERENT

| Feature | RepoGinie | Typical LLM Chat |
|---|---|---|
| Data source | Actual live GitHub code | LLM training data (static) |
| Hallucination | Very low — answers grounded in real code | High — LLM guesses |
| Repo size | Can handle 200+ files via chunking | Can't — context limit |
| Provider flexibility | OpenAI, Gemini, Claude | Usually locked to one |
| API key handling | Yours, stored locally, never on server | Often stored on server |
| Indexing | Semantic vector search | Keyword or none |
| Fresh code | Fetches live from GitHub API | Training data may be outdated |

**Compared to tools like GitHub Copilot:**  
Copilot works in your IDE on your local files. RepoGinie works on *any* public repo without cloning it — from a browser.

**Compared to tools like Phind / Perplexity for code:**  
They search documentation and Stack Overflow. RepoGinie searches the *actual source code of that specific repo*.

---

## 5. TECH STACK

| Layer | Technology | Why This Choice |
|---|---|---|
| Frontend | Next.js (React) + TypeScript | Fast, SEO-friendly, great DX |
| Styling | Tailwind CSS | Utility-first, fast iteration |
| Backend | FastAPI (Python) | Async, fast, auto-docs, best AI ecosystem |
| Vector DB | Pinecone (Cloud) | Managed, scalable, fast ANN search |
| Embeddings | OpenAI text-embedding-3-small / Gemini embedding-001 | High quality, well-supported |
| LLM | OpenAI GPT-4o / Google Gemini 2.5 / Anthropic Claude | Multi-provider flexibility |
| LLM Framework | LangChain | Abstracts provider differences, prompt templates |
| GitHub Ingestion | GitHub REST API | No cloning needed, works on any public repo |
| Text Splitting | LangChain RecursiveCharacterTextSplitter | Smart overlap, context preservation |

---

## 6. CODEBASE OVERVIEW

```
RepoGieni/
├── backend/
│   ├── main.py              ← FastAPI app, /analyze and /answer endpoints
│   ├── rag.py               ← Re-exports all core modules (clean public API)
│   ├── requirements.txt     ← Python dependencies
│   └── core/
│       ├── github.py        ← Fetches repo files via GitHub API
│       ├── chunker.py       ← Splits documents into 1000-char chunks (200 overlap)
│       ├── vector_store.py  ← Pinecone: create index, upsert vectors, search
│       ├── qa.py            ← Builds prompt + calls LLM with retrieved context
│       └── providers.py     ← Returns correct embeddings + LLM per provider
├── frontend/
│   └── src/
│       ├── app/
│       │   ├── page.tsx     ← Landing page with repo URL input
│       │   └── chat/page.tsx← Chat UI with sidebar for repo info
│       ├── components/
│       │   ├── Navbar.tsx   ← API key modal (save to localStorage)
│       │   └── Footer.tsx   ← Footer links
│       └── lib/
│           ├── api.ts       ← fetch() wrappers for /analyze and /answer
│           └── apiKeyStorage.ts ← localStorage read/write for API keys
```

### Core Flow in ~5 Steps:

**Indexing (`/analyze`):**
1. `github.py` → calls GitHub API, fetches up to 200 files (py, js, ts, md, etc.)
2. `chunker.py` → splits each file into 1000-char chunks with 200-char overlap
3. `providers.py` → loads the correct embedding model for the selected provider
4. `vector_store.py` → detects embedding dimensions, creates Pinecone index if needed, upserts all vectors in batches of 100

**Querying (`/answer`):**
1. User question → embed with same model
2. `vector_store.py` → query Pinecone with owner+repo filter, return top 6 matches
3. `qa.py` → format context blocks with file paths, build prompt, call LLM
4. Return answer text to frontend

---

## 7. BASIC QUESTIONS

---

**Q: What is RAG?**

RAG stands for Retrieval Augmented Generation. It's a technique where instead of relying solely on an LLM's training data, you first *retrieve* relevant documents from an external knowledge base and then *augment* the LLM's prompt with that context before generating an answer.

It solves two problems:
- LLMs have a context window limit — you can't send huge documents
- LLMs hallucinate when they don't know something — grounding them in retrieved text reduces this

---

**Q: What is a vector embedding?**

An embedding is a way to represent text as a list of numbers (a vector) such that text with similar *meaning* gets similar vectors.

For example, "authentication flow" and "login middleware" would have vectors that are close together in vector space, even though they share no words. This enables *semantic* search — finding things by meaning, not just keyword matching.

In RepoGinie, both code chunks and user questions are converted to vectors. We find the closest code chunks to the question vector and retrieve those.

---

**Q: What is cosine similarity?**

Cosine similarity measures the angle between two vectors. If vectors point in the same direction (angle = 0), similarity = 1. If perpendicular (angle = 90°), similarity = 0.

It's preferred over Euclidean distance for embeddings because it focuses on direction (meaning) rather than magnitude (length of text). Pinecone uses cosine similarity by default for semantic search.

---

**Q: Why FastAPI and not Flask or Django?**

- FastAPI is async natively — important for I/O bound tasks like calling GitHub API, Pinecone, and LLM APIs
- It's faster than Flask for concurrent requests
- Auto-generates OpenAPI docs from type hints
- Pydantic validation built-in — request/response models are automatically validated
- Django is overkill for a pure API backend with no ORM or admin panel needed

---

**Q: Why Next.js for the frontend?**

- React-based — component model, hooks, TypeScript support
- File-system routing — `/chat` folder becomes `/chat` route automatically
- SSR and SSG support for future SEO needs
- `"use client"` directive gives fine control over what runs on client vs server
- Great ecosystem (Tailwind, Lucide icons, Sonner toasts)

---

**Q: What does `chunk_size=1000, chunk_overlap=200` mean?**

Each file is split into pieces of max 1000 characters. Adjacent chunks share 200 characters of overlap.

The overlap is crucial — if a function definition starts at character 990 and a docstring explaining it starts at character 1010, without overlap those two pieces would be in separate chunks with no connection. Overlap ensures context isn't lost at boundaries.

---

**Q: Why Python for the backend?**

Python has the dominant AI/ML ecosystem:
- LangChain, LlamaIndex — RAG frameworks
- Pinecone, Weaviate, Chroma — vector DB clients
- OpenAI, Anthropic, Google GenAI — all have first-class Python SDKs
- NumPy, SciPy — numerical computing

Java/Node equivalents exist but are less mature for AI tooling.

---

**Q: How does the API key flow work?**

1. User opens the API Keys modal in the Navbar
2. They select a provider (OpenAI/Gemini/Anthropic), a model, and paste their key
3. `saveApiKey()` in `apiKeyStorage.ts` stores it in `localStorage` under the key `repo-gpt-api-key-{provider}`
4. When /analyze or /answer is called, `getApiKey()` reads it from localStorage
5. The key is sent in the request body to the FastAPI backend
6. The backend uses it to call the LLM/embedding API and discards it — it's never persisted server-side

**Key point: The server never stores the API key. It's stateless on the backend.**

---

## 8. INTERMEDIATE QUESTIONS

---

**Q: Walk me through the /analyze endpoint step by step.**

```
POST /analyze
{owner, repo, provider, api_key, collection_name}
         |
         ▼
sanitize_collection_name() — lowercase, hyphens only (Pinecone naming rules)
         |
         ▼
load_repo(owner, repo)
  → get_default_branch() via GitHub API
  → get_repo_tree() — recursive tree, filter by allowed extensions
  → for each file: get_file_content() — base64 decode, skip >200KB
  → returns list of {owner, repo, branch, path, text} dicts
         |
         ▼
chunk_documents(documents)
  → RecursiveCharacterTextSplitter(1000, 200)
  → returns list of {text, metadata} dicts
         |
         ▼
index_chunks(chunks, provider, api_key, pinecone_key, collection_name)
  → get_embeddings(provider, embed_key)
  → probe first chunk to detect actual embedding dimensions
  → _get_index() — create or reuse Pinecone index (handle dimension mismatch)
  → batch embed + upsert in groups of 100
  → returns {index, embeddings_model}
         |
         ▼
AnalyzeResponse(status, chunks_indexed, ...)
```

---

**Q: How does the /answer endpoint work?**

```
POST /answer
{owner, repo, question, provider, model, api_key, collection_name}
         |
         ▼
get_embeddings(provider, embed_key) → embeddings model
         |
         ▼
PineconeClient → connect to existing index
         |
         ▼
search_code(vector_store, owner, repo, question)
  → embed_query(question) → query vector
  → index.query(vector, top_k=6, filter={owner, repo}, include_metadata=True)
  → returns list of LangChain Document objects
         |
         ▼
answer_question(docs, question, provider, model, api_key)
  → format context: "File: path/to/file\n{code chunk}"
  → ChatPromptTemplate with system + human messages
  → get_llm(provider, model, api_key)
  → chain = prompt | llm
  → chain.invoke({context, question})
  → returns response.content (string)
         |
         ▼
AnswerResponse(answer, question, provider, model)
```

---

**Q: Why Pinecone over a local vector DB like Chroma or FAISS?**

- **Managed service** — no setup, no server maintenance, scales automatically
- **Persistent** — data survives restarts (local in-memory DBs like FAISS don't)
- **Cloud-native** — works in serverless deployments (Vercel, Render, Railway)
- **Metadata filtering** — Pinecone supports filter conditions at query time (`owner == X AND repo == Y`), which is essential here since multiple repos share one index

Trade-off: Pinecone has a free tier limit. For local development, Chroma or Qdrant would be cheaper. But for a hosted product, Pinecone is the right call.

*(Note: The README mentions Qdrant but the actual implementation uses Pinecone — that's a documentation gap to be aware of.)*

---

**Q: Explain the metadata filtering in Pinecone search.**

When we upsert vectors, each one has metadata: `{owner, repo, branch, path, text}`.

When searching, we filter: `{"owner": {"$eq": "facebook"}, "repo": {"$eq": "react"}}`.

This means if 10 different repos are indexed in the same Pinecone index, a question about `facebook/react` only retrieves chunks from that repo — not from other repos. This is how we support multi-repo storage in a single index.

---

**Q: Why do you detect embedding dimensions at runtime instead of hardcoding them?**

```python
test_vector = embeddings_model.embed_documents([texts[0]])
actual_dims = len(test_vector[0])
```

Different providers return different dimensions:
- OpenAI text-embedding-3-small → 1536 dims
- Gemini embedding-001 → 3072 dims

If a user previously indexed with OpenAI (1536 dims) and now switches to Gemini (3072 dims), the existing Pinecone index has the wrong dimension. The code detects this mismatch, deletes the old index, and creates a new one. Without this check, Pinecone would reject the upsert with a dimension error.

---

**Q: What is LangChain's LCEL (LangChain Expression Language)?**

In `qa.py`:
```python
chain = prompt | llm
response = chain.invoke({context, question})
```

The `|` operator is LCEL — it creates a pipeline. The output of `prompt` (a formatted message) is piped as input to `llm`. This is LangChain's way of composing modular components. It's clean, easy to extend (e.g., add a parser after the LLM), and works with async too.

---

**Q: How does RecursiveCharacterTextSplitter work?**

It tries to split text at natural boundaries in this order:
1. Double newlines (`\n\n`) — paragraph breaks
2. Single newlines (`\n`)
3. Spaces
4. Individual characters (last resort)

"Recursive" means it keeps splitting a chunk that's still too large by moving to the next separator. This preserves logical structure better than a naive fixed-size split.

---

**Q: Why only .py, .js, .ts, .jsx, .tsx, .java, .go, .rs, .cpp, .c, .md files?**

These are the file types that contain meaningful code or documentation. Filtering out binary files (images, compiled artifacts), config files (.json, .yaml), lock files (package-lock.json), and build outputs reduces noise, saves embedding cost, and improves retrieval quality.

Including `.md` catches README files, which often contain architecture explanations — valuable context.

---

**Q: Anthropic doesn't have an embeddings API — how do you handle that?**

```python
elif provider == "anthropic":
    embeddings = OpenAIEmbeddings(api_key=embed_api_key, model="text-embedding-3-small")
```

When the user selects Anthropic as the LLM provider, the system uses OpenAI's embedding model for the vector indexing. The user needs to provide an OpenAI API key as the `embed_api_key` separately. For the chat/generation part, Claude is used. This is a hybrid approach and is disclosed in the UI.

---

## 9. ADVANCED QUESTIONS

---

**Q: What are the limitations of your current chunking strategy?**

**Current:** Dumb character-based splitting at 1000 chars with 200 overlap.

**Problems:**
1. **Splits functions in half** — a 1200-character function gets split into two chunks. The second chunk has no function signature, making it hard for the LLM to understand.
2. **No semantic awareness** — doesn't know where a class ends or where imports stop.
3. **Language-agnostic** — treats Python and JavaScript the same way.

**Better approaches:**
- **AST-based splitting** — parse the code into an Abstract Syntax Tree and split at function/class boundaries
- **Tree-sitter** — a language parser that can split code at logical units across 40+ languages
- **Semantic chunking** — split where embedding similarity drops (content shift = chunk boundary)

---

**Q: How would you handle a very large repository (e.g., 10,000 files)?**

Current hard limit is 200 files (`MAX_FILES = 200`). For larger repos:

1. **Smart file selection** — prioritize files by relevance: entry points (main.py, index.js), recently modified files, files in src/ over node_modules
2. **Async ingestion with a queue** — process files in parallel using asyncio or a task queue (Celery, ARQ) instead of sequentially
3. **Streaming response** — return a job ID immediately, process in background, let frontend poll for status
4. **Incremental indexing** — only re-index files that have changed since last index (compare git commit SHA)
5. **Tiered storage** — hot tier (Pinecone) for recently accessed repos, cold tier (S3) for rarely accessed

---

**Q: How would you prevent re-indexing the same repository every time?**

Add a **caching layer**:
1. Store a mapping of `{owner/repo → last_indexed_commit_sha}` in a database (Redis or Postgres)
2. On each `/analyze` call, check the current HEAD commit SHA via GitHub API
3. If it matches the stored SHA, skip indexing and return "already up to date"
4. If changed, re-index only modified files (using the GitHub Compare API)

This is mentioned in the Roadmap as "Repository caching."

---

**Q: What's the risk of storing user API keys in localStorage?**

- **XSS (Cross-Site Scripting)** — if a malicious script runs on the page, it can read localStorage. Mitigations: Content Security Policy headers, sanitizing user input, no third-party scripts with `eval`.
- **Not encrypted** — localStorage stores in plain text. An attacker with physical access to the machine can read it.
- **Better alternative** — store in `httpOnly` cookies (not accessible via JS) with server-side session, but that requires a backend auth system.

For a personal dev tool, localStorage is acceptable. For a production SaaS, you'd want server-side session management with encrypted token storage.

---

**Q: How does cosine similarity work internally in Pinecone's ANN search?**

Pinecone doesn't do exact exhaustive search — that would be O(n) for every query. It uses **Approximate Nearest Neighbor (ANN)** algorithms like HNSW (Hierarchical Navigable Small World graphs).

HNSW builds a multi-layer graph where each vector is connected to its nearest neighbors. At query time, it traverses this graph greedily, pruning branches that move away from the query vector. This gives sub-linear query time (O(log n)) with a small accuracy trade-off — the result is "approximately" the nearest neighbors, not guaranteed exact.

For our use case, approximate is fine — getting 5 out of the 6 most relevant chunks is good enough.

---

**Q: Explain the batch upsert logic and why batch_size=100.**

```python
for i in range(batch_size, len(texts), batch_size):
    vectors = embeddings_model.embed_documents(batch_texts)
    index.upsert(vectors=records)
```

**Why batch?**
- Pinecone's API has a max upsert size limit (~2MB per request / ~100 vectors)
- Embedding APIs have rate limits — batching respects those
- Network efficiency — one round trip per 100 records vs 100 round trips

**Why 100 specifically?**
Pinecone recommends 100 vectors per upsert for optimal throughput. Each vector is ~6KB (1536 floats × 4 bytes + metadata), so 100 vectors ≈ 600KB — well under the 2MB limit.

---

**Q: How does the LCEL chain handle different LLM response formats?**

```python
chain = prompt | llm
response = chain.invoke({...})
return response.content
```

LangChain normalizes the response object across providers. Whether GPT-4o, Claude, or Gemini is used, `response.content` always returns the text string. Under the hood:
- OpenAI → `ChatCompletion.choices[0].message.content`
- Anthropic → `Message.content[0].text`
- Google → `GenerateContentResponse.text`

LangChain's `ChatOpenAI`, `ChatAnthropic`, `ChatGoogleGenerativeAI` all return a `BaseMessage` object with `.content`. This is the abstraction value — you swap providers by changing one line.

---

**Q: What happens if the GitHub API rate limit is hit?**

The current code calls `r.raise_for_status()`. GitHub returns HTTP 403 or 429 on rate limit. This propagates as an `HTTPException(500)` to the frontend.

**Better handling:**
1. Check `X-RateLimit-Remaining` header before making calls
2. If near 0, wait until `X-RateLimit-Reset` (Unix timestamp in the header)
3. Implement exponential backoff with jitter for retries
4. Use GitHub Apps (higher rate limit: 5000 req/hr authenticated vs 60 req/hr unauthenticated)

---

## 10. SYSTEM DESIGN

---

**Q: Design RepoGinie for 100,000 users and 1M indexed repositories.**

**Current Architecture (single instance):**
```
User → Next.js → FastAPI (single process) → Pinecone → GitHub API
```

**Scaled Architecture:**

```
Users
  ↓
CDN (Cloudflare) → Next.js (Vercel, serverless)
  ↓
API Gateway (rate limiting, auth)
  ↓
Load Balancer
  ↓
FastAPI Pods (Kubernetes, horizontal scaling)
  ↓
┌──────────────────────────────────────┐
│ Message Queue (Redis/SQS)            │  ← async indexing jobs
│ Worker Pods (embedding + upsert)     │
└──────────────────────────────────────┘
  ↓
Pinecone (multiple namespaces per tier)
  ↓
Cache Layer (Redis)  ← skip re-indexing same SHA
  ↓
PostgreSQL  ← repo index state, user sessions
  ↓
GitHub API  ← with GitHub App for higher rate limits
```

**Key Design Decisions:**
1. **Decouple indexing from the request** — `/analyze` returns a job ID immediately, a background worker does the actual indexing. Frontend polls or uses WebSocket for status.
2. **Namespace per user** in Pinecone to isolate data
3. **Redis cache** — if repo@SHA is already indexed, skip everything
4. **CDN for static assets** — Next.js build artifacts cached at edge
5. **Auth layer** — JWT-based auth to tie repos to user accounts

---

**Q: How would you add streaming responses to the chat?**

Instead of waiting for the full LLM response, stream tokens as they arrive:

**Backend (FastAPI):**
```python
from fastapi.responses import StreamingResponse

async def stream_answer():
    async for chunk in llm.astream({context, question}):
        yield f"data: {chunk.content}\n\n"

return StreamingResponse(stream_answer(), media_type="text/event-stream")
```

**Frontend:**
```typescript
const response = await fetch('/answer/stream', {...})
const reader = response.body.getReader()
while (true) {
  const { done, value } = await reader.read()
  if (done) break
  setMessages(prev => append token to last message)
}
```

This uses **Server-Sent Events (SSE)** — the connection stays open and the server pushes tokens as they arrive. Users see the answer being typed out in real time, which dramatically improves perceived performance.

---

**Q: How would you implement repository caching / avoid re-indexing?**

```
/analyze request
    ↓
Fetch current HEAD SHA from GitHub API
    ↓
Check Redis: repo_cache:{owner}/{repo} → {sha, indexed_at}
    ↓
If SHA matches → return cached status immediately (skip indexing)
    ↓
If SHA different or not cached:
    → Run full indexing pipeline
    → Store new SHA in Redis with TTL (e.g., 24 hours)
    → Update PostgreSQL with indexing metadata
```

For partial updates (only some files changed):
- Use GitHub's `/compare/{base}...{head}` API to get changed files
- Delete old vectors for those files from Pinecone (filter by `path`)
- Re-index only the changed files
- Update the cached SHA

---

**Q: How would you add multi-user support and access control?**

1. **Auth** — JWT tokens (NextAuth.js on frontend, FastAPI dependency injection on backend)
2. **User namespaces** in Pinecone: `namespace = f"{user_id}-{owner}-{repo}"`
3. **Private repo support** — user OAuth-connects their GitHub account, we use their token to fetch private repos
4. **Rate limiting** — per user, per day limits on indexing (it costs money per embedding call)
5. **Soft delete** — when a user deletes a repo from their account, mark vectors as deleted (lazy cleanup) rather than expensive immediate Pinecone deletion

---

**Q: How would you make the system fault-tolerant?**

1. **Idempotent indexing** — if a job fails halfway, re-running it should be safe. Using `uuid` for vector IDs means duplicates are overwritten, not doubled.
2. **Dead letter queue** — failed indexing jobs go to a DLQ for manual review
3. **Circuit breaker** — if GitHub API or Pinecone is down, fail fast and return a clear error rather than hanging
4. **Health checks** — `/health` endpoint already exists; extend it to check downstream dependencies
5. **Graceful degradation** — if Pinecone is slow, return cached results from Redis even if slightly stale

---

**Q: What's the latency breakdown for a single query?**

| Step | Approx Time |
|---|---|
| Frontend → Backend network | ~50ms |
| Embed the question | ~200ms |
| Pinecone query | ~100ms |
| LLM generation (GPT-4o) | ~1-3s |
| Backend → Frontend | ~50ms |
| **Total** | **~1.5-3.5s** |

The LLM call dominates. Streaming helps perceived latency — users see words appearing vs waiting for the full response.

---

## 11. PRODUCTION-LEVEL QUESTIONS

---

**Q: How would you handle API key security in production?**

**Current:** Keys stored in browser `localStorage`, sent in request body.

**Production approach:**
1. **Never send API keys to your own server** — send them directly to the LLM provider from the client
2. Or: **Proxy with server-side keys** — your backend holds the keys, users authenticate to your service, you bill them based on usage
3. **Encryption at rest** — if storing keys server-side, encrypt with AES-256 using a KMS (AWS KMS, HashiCorp Vault)
4. **Audit logging** — log every API key usage (not the key itself, just provider + timestamp + user)

---

**Q: How would you monitor this in production?**

1. **Metrics (Prometheus + Grafana):**
   - Request rate, error rate, latency per endpoint
   - Pinecone query latency
   - Embedding API call volume and cost
   - Queue depth for indexing jobs

2. **Logging (structured JSON, ELK stack or Datadog):**
   - Request ID correlation across services
   - Error traces with full context

3. **Tracing (OpenTelemetry):**
   - Distributed trace from frontend → FastAPI → Pinecone → LLM
   - Identify bottlenecks

4. **Alerting:**
   - Error rate > 1% → PagerDuty
   - Pinecone p99 latency > 500ms → alert
   - GitHub API 429s → alert

---

**Q: How would you handle the cost of embeddings at scale?**

- **Caching embeddings** — if the same file hasn't changed (same SHA), don't re-embed it
- **Batch embedding** — already done (batch_size=100), but could be increased
- **Cheaper models** — `text-embedding-3-small` ($0.02/1M tokens) vs `text-embedding-ada-002` ($0.10/1M tokens)
- **Quantization** — store int8 vectors instead of float32 (4x compression, ~1% accuracy loss)
- **Usage caps** — limit free users to repos under 50 files, paid users get full indexing

---

**Q: How would you test this system?**

**Unit Tests:**
```python
# Test chunker
def test_chunk_preserves_metadata():
    docs = [{"text": "x"*2000, "owner": "a", "repo": "b", "branch": "main", "path": "test.py"}]
    chunks = chunk_documents(docs)
    assert all(c["metadata"]["owner"] == "a" for c in chunks)
    assert len(chunks) >= 2  # 2000 chars → at least 2 chunks of 1000

# Test GitHub URL parsing (frontend)
test("parses github URL correctly", () => {
    expect(parseUrl("https://github.com/facebook/react")).toEqual({owner: "facebook", repo: "react"})
})
```

**Integration Tests:**
- Mock GitHub API responses with `pytest-httpx` or `respx`
- Mock Pinecone with a local Chroma instance
- Test full `/analyze` → `/answer` round trip

**E2E Tests:**
- Playwright: paste a known public repo URL, verify indexing success message, ask a known question, verify the answer contains expected keywords

---

**Q: What security vulnerabilities exist and how would you fix them?**

1. **CORS: `allow_origins=["*"]`** — allows any domain to call the API.  
   Fix: Set explicitly `allow_origins=["https://repoginie.com"]` in production.

2. **No input validation on owner/repo** — a malicious user could pass `../../etc/passwd`.  
   Fix: Validate with regex `^[a-zA-Z0-9_.-]+$` before passing to GitHub API.

3. **Rate limit abuse** — no per-IP or per-user rate limiting on `/analyze`.  
   Fix: Add `slowapi` (FastAPI rate limiter) or an API Gateway layer.

4. **GitHub token exposed in server logs** — `print()` statements log provider and collection details.  
   Fix: Never log sensitive values; use structured logging with secret masking.

5. **No request size limit** — a massive request body could memory-exhaust the server.  
   Fix: FastAPI's `max_content_size` middleware or reverse proxy (nginx) limits.

---

**Q: How would you deploy this?**

**Frontend:** Vercel (Next.js native, zero config, CDN global)

**Backend:** 
- Railway or Render for small scale (easy, $5/month)
- AWS ECS or Google Cloud Run for production (containerized FastAPI)
- Dockerfile: `FROM python:3.11-slim`, install requirements, `CMD uvicorn main:app`

**Vector DB:** Pinecone Cloud (already using managed service — no change)

**CI/CD:**
- GitHub Actions: on push to main → run tests → build Docker image → push to ECR → deploy to ECS
- Preview deployments on PRs via Railway/Render

**Environment Variables:**
- `PINECONE_API_KEY` — never in code, always in env
- `GITHUB_TOKEN` — GitHub Personal Access Token for API calls
- `PINECONE_INDEX_NAME` — index name to use

---

## 12. WHAT I'D DO DIFFERENTLY / IMPROVEMENTS

1. **Async indexing pipeline** — current `/analyze` blocks the request for potentially minutes. Should return a job ID and process in background.

2. **AST-based chunking** — use tree-sitter to split at function/class boundaries instead of character count.

3. **Hybrid search** — combine Pinecone vector search (semantic) with BM25 keyword search (exact match). Many code queries contain exact function names — hybrid search handles both.

4. **Repository caching** — store `{repo → last SHA}` in Redis. Skip re-indexing if nothing changed.

5. **Fix CORS** — `allow_origins=["*"]` is a security hole. Lock it down in production.

6. **Update README** — mentions Qdrant but code uses Pinecone. Misleading for contributors.

7. **Streaming responses** — use SSE to stream LLM tokens in real-time instead of waiting for the full response.

8. **Auth + user accounts** — currently stateless. Adding accounts would allow saving chat history, managing indexed repos, and setting usage limits.

9. **Source highlighting** — responses could include direct GitHub file links with line numbers so users can jump to the exact code referenced.

10. **Evaluation pipeline** — a RAG system's quality should be measured. Build a test set of (question, expected_answer, expected_source_file) tuples and evaluate precision/recall of retrieval.

---

## QUICK REFERENCE CHEAT SHEET

| What | Answer |
|---|---|
| What is the project? | AI chat interface for any GitHub repo using RAG |
| Core algorithm | RAG — chunk → embed → store → retrieve → generate |
| Backend framework | FastAPI (Python) |
| Frontend framework | Next.js (TypeScript) |
| Vector DB | Pinecone (cloud managed) |
| Embedding models | OpenAI text-embedding-3-small (1536d), Gemini embedding-001 (3072d) |
| LLM providers | OpenAI GPT-4o, Google Gemini 2.5, Anthropic Claude |
| Chunk size | 1000 chars, 200 overlap |
| Max files per repo | 200 |
| Max file size | 200KB |
| Retrieval top-k | 6 chunks per query |
| API key storage | Browser localStorage (never server-side) |
| Key design decision | Metadata filtering in Pinecone enables multi-repo single index |
| Biggest limitation | No caching (re-indexes same repo every time) |
| Biggest improvement | Async indexing + AST-based chunking + streaming responses |

---

*Good luck with the interview. You built something real — own it confidently.*
