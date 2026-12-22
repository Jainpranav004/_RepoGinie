import os
import re
import traceback

from typing import Optional

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from dotenv import load_dotenv
from pinecone import Pinecone as PineconeClient

from core.qa import answer_question
from core.vector_store import search_code, index_chunks
from core.providers import get_embeddings, resolve_embeddings
from core.github import load_repo
from core.chunker import chunk_documents


# Load environment variables
load_dotenv()


# Initialize FastAPI
app = FastAPI(
    title="RepoGinie API",
    description="AI-powered GitHub repository analysis using Hybrid RAG",
    version="2.0.0"
)


# CORS configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


# ============================================================
# Utility Functions
# ============================================================

def sanitize_collection_name(name: str) -> str:

    name = name.lower()

    name = re.sub(r"[^a-z0-9-]", "-", name)

    name = re.sub(r"-+", "-", name)

    name = name.strip("-")

    return name


def get_index_name() -> str:

    index_name = os.getenv(
        "PINECONE_INDEX_NAME",
        "repo-gpt"
    )

    return sanitize_collection_name(index_name)


def log_error(stage: str, exc: Exception):

    print("\n" + "=" * 60)
    print("❌ ERROR OCCURRED")
    print(f"Stage: {stage}")
    print(f"Error Type: {type(exc).__name__}")

    for frame in traceback.extract_tb(exc.__traceback__):

        print(
            f"File: {frame.filename} | "
            f"Line: {frame.lineno} | "
            f"Function: {frame.name}"
        )

    print("=" * 60 + "\n")


# ============================================================
# Request and Response Models
# ============================================================

class AnalyzeRequest(BaseModel):

    owner: str
    repo: str
    provider: str
    api_key: str
    embed_provider: Optional[str] = None
    embed_api_key: Optional[str] = None
    collection_name: str = "repo-gpt"


class AnalyzeResponse(BaseModel):

    status: str
    message: str
    owner: str
    repo: str
    collection_name: str
    chunks_indexed: int
    snapshot_id: str
    cached_vectors: int
    new_vectors: int


class AnswerRequest(BaseModel):

    owner: str
    repo: str
    question: str
    provider: str
    snapshot_id: str
    model: str
    api_key: str
    embed_provider: Optional[str] = None
    embed_api_key: Optional[str] = None
    collection_name: str = "repo-gpt"


class AnswerResponse(BaseModel):

    answer: str
    question: str
    snapshot_id: str
    provider: str
    model: str


# ============================================================
# Health Check
# ============================================================

@app.get("/health")
def health_check():

    return {
        "status": "ok",
        "application": "RepoGinie",
        "version": "2.0.0"
    }


# ============================================================
# Repository Analysis Endpoint
# ============================================================

@app.post("/analyze", response_model=AnalyzeResponse)
def analyze(request: AnalyzeRequest):

    stage = "Initialization"

    try:

        index_name = get_index_name()

        print("\n" + "=" * 60)
        print("📋 ANALYZE REQUEST")
        print("=" * 60)

        print(
            f"Repository: {request.owner}/{request.repo}"
        )

        print(f"Provider: {request.provider}")
        print(f"Pinecone Index: {index_name}")

        print("=" * 60 + "\n")

        # ----------------------------------------------------
        # Step 1: Resolve embedding configuration
        # ----------------------------------------------------

        stage = "Embedding configuration"

        try:

            embed_provider, embed_key = resolve_embeddings(
                provider=request.provider,
                api_key=request.api_key,
                embed_provider=request.embed_provider,
                embed_api_key=request.embed_api_key
            )

        except ValueError as exc:

            raise HTTPException(
                status_code=400,
                detail=str(exc)
            ) from exc

        print(f"Embedding Provider: {embed_provider}")

        # ----------------------------------------------------
        # Step 2: Load repository from GitHub
        # ----------------------------------------------------

        stage = "GitHub repository ingestion"

        print("📥 Loading repository from GitHub...")

        documents = load_repo(
            request.owner,
            request.repo
        )

        if not documents:

            raise HTTPException(
                status_code=404,
                detail=(
                    f"No eligible files found in "
                    f"{request.owner}/{request.repo}"
                )
            )

        print(f"✅ Loaded {len(documents)} files")

        # ----------------------------------------------------
        # Step 3: Chunk documents
        # ----------------------------------------------------

        stage = "Document chunking"

        print("✂️ Chunking documents...")

        chunks = chunk_documents(documents)

        if not chunks:

            raise HTTPException(
                status_code=422,
                detail="No valid chunks generated from repository"
            )

        print(f"✅ Created {len(chunks)} chunks")

        # ----------------------------------------------------
        # Step 4: Generate embeddings and index chunks
        # ----------------------------------------------------

        stage = "Embedding generation and Pinecone indexing"

        print("🚀 Indexing chunks into Pinecone...")

        index_result = index_chunks(
            chunks=chunks,
            provider=embed_provider,
            api_key=embed_key,
            pinecone_api_key=os.getenv("PINECONE_API_KEY"),
            collection_name=index_name
        )

        # ----------------------------------------------------
        # Step 5: Prepare response
        # ----------------------------------------------------

        stage = "Analysis response generation"

        print("\n" + "=" * 60)
        print("✅ REPOSITORY ANALYSIS COMPLETE")

        print(
            f"Total Vectors: "
            f"{index_result['total_vectors']}"
        )

        print(
            f"Cached Vectors: "
            f"{index_result['cached_vectors']}"
        )

        print(
            f"New Vectors: "
            f"{index_result['new_vectors']}"
        )

        print(
            f"Snapshot ID: "
            f"{index_result['snapshot_id'][:12]}"
        )

        print("=" * 60 + "\n")

        return AnalyzeResponse(
            status="success",
            message=(
                f"Successfully analyzed "
                f"{request.owner}/{request.repo}"
            ),
            owner=request.owner,
            repo=request.repo,
            collection_name=index_name,
            chunks_indexed=index_result["total_vectors"],
            snapshot_id=index_result["snapshot_id"],
            cached_vectors=index_result["cached_vectors"],
            new_vectors=index_result["new_vectors"]
        )

    except HTTPException:

        raise

    except Exception as exc:

        log_error(stage, exc)

        if (
            "429" in str(exc)
            or "RESOURCE_EXHAUSTED" in str(exc)
        ):

            raise HTTPException(
                status_code=429,
                detail=(
                    "API rate limit exceeded. "
                    "Please wait before retrying."
                )
            ) from exc

        raise HTTPException(
            status_code=500,
            detail=f"Repository analysis failed during {stage}."
        ) from exc


# ============================================================
# Question Answering Endpoint
# ============================================================

@app.post("/answer", response_model=AnswerResponse)
def answer(request: AnswerRequest):

    stage = "Initialization"

    try:

        index_name = get_index_name()

        print("\n" + "=" * 60)
        print("💬 ANSWER REQUEST")
        print("=" * 60)

        print(
            f"Repository: {request.owner}/{request.repo}"
        )

        print(f"LLM Provider: {request.provider}")
        print(f"LLM Model: {request.model}")
        print(f"Embedding Provider: {request.embed_provider}")
        print(f"Index: {index_name}")
        print(f"Snapshot ID: {request.snapshot_id[:12]}")

        print("=" * 60 + "\n")

        # ----------------------------------------------------
        # Step 1: Validate question
        # ----------------------------------------------------

        stage = "Question validation"

        if not request.question.strip():

            raise HTTPException(
                status_code=400,
                detail="Question cannot be empty."
            )

        if not request.snapshot_id.strip():

            raise HTTPException(
                status_code=400,
                detail="Snapshot ID is required."
            )

        # ----------------------------------------------------
        # Step 2: Resolve embedding provider
        # ----------------------------------------------------

        stage = "Embedding provider resolution"

        try:

            embed_provider, embed_key = resolve_embeddings(
                provider=request.provider,
                api_key=request.api_key,
                embed_provider=request.embed_provider,
                embed_api_key=request.embed_api_key
            )

        except ValueError as exc:

            raise HTTPException(
                status_code=400,
                detail=str(exc)
            ) from exc

        print(
            f"✅ Resolved embedding provider: "
            f"{embed_provider}"
        )

        # ----------------------------------------------------
        # Step 3: Initialize embedding model
        # ----------------------------------------------------

        stage = "Embedding model initialization"

        embeddings, dimensions = get_embeddings(
            embed_provider,
            embed_key
        )

        print(
            f"✅ Embedding model initialized "
            f"({dimensions} dimensions)"
        )

        # ----------------------------------------------------
        # Step 4: Initialize Pinecone
        # ----------------------------------------------------

        stage = "Pinecone connection"

        pinecone_api_key = os.getenv("PINECONE_API_KEY")

        if not pinecone_api_key:

            raise HTTPException(
                status_code=500,
                detail="Pinecone API key is not configured."
            )

        pc = PineconeClient(
            api_key=pinecone_api_key
        )

        index = pc.Index(index_name)

        vector_store = {
            "index": index,
            "embeddings_model": embeddings
        }

        print("✅ Pinecone client initialized")

        # ----------------------------------------------------
        # Step 5: Hybrid retrieval
        # ----------------------------------------------------

        stage = "Hybrid retrieval"

        print("🔍 Searching relevant code...")

        docs = search_code(
            vector_store=vector_store,
            owner=request.owner,
            repo=request.repo,
            question=request.question,
            provider=embed_provider,
            snapshot_id=request.snapshot_id,
            top_k=6
        )

        if not docs:

            raise HTTPException(
                status_code=404,
                detail=(
                    "No relevant code found. "
                    "Please verify your repository and snapshot."
                )
            )

        print(f"✅ Retrieved {len(docs)} relevant chunks")

        for i, doc in enumerate(docs, start=1):

            print(
                f"  {i}. "
                f"{doc.metadata.get('path', 'unknown')} "
                f"| Symbol: "
                f"{doc.metadata.get('symbol', 'unknown')} "
                f"| RRF Score: "
                f"{doc.metadata.get('rrf_score', 0):.5f}"
            )

        # ----------------------------------------------------
        # Step 6: Generate grounded answer
        # ----------------------------------------------------

        stage = "LLM answer generation"

        print("🤖 Generating answer...")

        result = answer_question(
            docs=docs,
            question=request.question,
            provider=request.provider,
            model=request.model,
            api_key=request.api_key
        )

        if not result:

            raise HTTPException(
                status_code=502,
                detail="The language model returned an empty response."
            )

        print("✅ Answer generated successfully")

        # ----------------------------------------------------
        # Step 7: Return response
        # ----------------------------------------------------

        stage = "Answer response validation"

        response = AnswerResponse(
            answer=result,
            question=request.question,
            snapshot_id=request.snapshot_id,
            provider=request.provider,
            model=request.model
        )

        print("\n" + "=" * 60)
        print("✅ QUESTION ANSWERED SUCCESSFULLY")
        print("=" * 60 + "\n")

        return response

    except HTTPException:

        raise

    except Exception as exc:

        log_error(stage, exc)

        if (
            "429" in str(exc)
            or "RESOURCE_EXHAUSTED" in str(exc)
        ):

            raise HTTPException(
                status_code=429,
                detail=(
                    "API rate limit exceeded. "
                    "Please wait before retrying."
                )
            ) from exc

        raise HTTPException(
            status_code=500,
            detail=f"Answer generation failed during {stage}."
        ) from exc


# ============================================================
# Application Entry Point
# ============================================================

if __name__ == "__main__":

    import uvicorn

    port = int(os.getenv("PORT", "8000"))

    uvicorn.run(
        app,
        host="0.0.0.0",
        port=port
    )