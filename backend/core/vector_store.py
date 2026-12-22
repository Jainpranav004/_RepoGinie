import os
import time
import hashlib
import json

from pinecone import Pinecone as PineconeClient, ServerlessSpec
from dotenv import load_dotenv

from core.hybrid import (
    build_keyword_index,
    hybrid_search
)

from core.providers import (
    get_embeddings,
    EMBEDDING_MODELS,
    EMBEDDING_DIMENSIONS
)

load_dotenv()

def namespace_for(
    owner: str,
    repo: str,
    provider: str,
    snapshot_id: str
) -> str:

    model = EMBEDDING_MODELS[provider]

    return (
        f"{owner.lower()}/"
        f"{repo.lower()}/"
        f"{model}/"
        f"{snapshot_id}"
    )

def _get_index(pc, index_name, dimensions):
    print(f"\n🔍 Checking Pinecone index: '{index_name}'")
    existing = [idx.name for idx in pc.list_indexes().indexes]
    
    if index_name in existing:
        # Check if existing index has correct dimensions
        index_info = pc.describe_index(index_name)
        existing_dims = index_info.dimension
        
        print(f"   📊 Index exists with {existing_dims} dimensions")
        print(f"   📊 Need {dimensions} dimensions")
        
        if existing_dims != dimensions:
            raise ValueError(
                f"Embedding dimension mismatch for index '{index_name}'. "
                f"Existing dimension: {existing_dims}, "
                f"Requested dimension: {dimensions}. "
                "Use a compatible embedding model or a separate index."
            )

        print("✅ Dimensions match! Reusing existing index")

        return pc.Index(index_name)
    
    print(f"➕ Creating new Pinecone index with {dimensions} dimensions...")
    pc.create_index(
        name=index_name,
        dimension=dimensions,
        metric="cosine",
        spec=ServerlessSpec(cloud="aws", region="us-east-1")
    )
    # Poll until ready
    for attempt in range(20):
        try:
            info = pc.describe_index(index_name)
            if info.status.ready:
                print(f"   ✅ Index created and ready!")
                break
        except:
            pass
        if attempt < 19:
            time.sleep(3)
    
    return pc.Index(index_name)
def index_chunks(
    chunks,
    provider,
    api_key,
    pinecone_api_key=None,
    collection_name="repo-gpt",
    embed_api_key=None
):

    if not chunks:
        raise ValueError("No chunks available for indexing")

    embed_key = embed_api_key or api_key

    pc_key = (
        pinecone_api_key
        or os.getenv("PINECONE_API_KEY")
    )

    if not pc_key:
        raise ValueError("Pinecone API key is missing")

    embeddings_model, _ = get_embeddings(
        provider,
        embed_key
    )

    metadata = chunks[0]["metadata"]

    owner = metadata["owner"]
    repo = metadata["repo"]

    # Generate deterministic snapshot ID
    snapshot_id = hashlib.sha256(
        json.dumps(
            chunks,
            sort_keys=True,
            separators=(",", ":")
        ).encode("utf-8")
    ).hexdigest()

    namespace = namespace_for(
        owner,
        repo,
        provider,
        snapshot_id
    )

    pc = PineconeClient(api_key=pc_key)

    dimensions = EMBEDDING_DIMENSIONS[provider]

    index = _get_index(
        pc,
        collection_name,
        dimensions
    )

    batch_size = 25

    new_vectors = 0
    cached_vectors = 0

    print(f"Total chunks: {len(chunks)}")
    print(f"Snapshot ID: {snapshot_id[:12]}")
    print("Checking existing embeddings...")

    for start in range(0, len(chunks), batch_size):

        batch = chunks[start:start + batch_size]

        ids = [
            str(start + i)
            for i in range(len(batch))
        ]

        # Fetch existing vectors from Pinecone
        existing = index.fetch(
            ids=ids,
            namespace=namespace
        ).vectors

        # Identify missing embeddings
        missing = [
            (vector_id, chunk)
            for vector_id, chunk in zip(ids, batch)
            if vector_id not in existing
        ]

        cached_vectors += len(batch) - len(missing)

        # Skip completely cached batches
        if not missing:
            print(
                f"Cache hit: {len(batch)} vectors reused"
            )
            continue

        texts = [
            chunk["text"]
            for _, chunk in missing
        ]

        print(
            f"Generating {len(texts)} new embeddings..."
        )

        vectors = embeddings_model.embed_documents(
            texts
        )

        if any(len(vector) != dimensions for vector in vectors):
            raise ValueError(
                "Generated embedding dimensions do not "
                "match the configured index dimensions."
            )

        records = []

        for (vector_id, chunk), vector in zip(
            missing,
            vectors,
            strict=True
        ):

            records.append(
                {
                    "id": vector_id,
                    "values": vector,
                    "metadata": {
                        **chunk["metadata"],
                        "text": chunk["text"],
                        "embedding_model": EMBEDDING_MODELS[provider]
                    }
                }
            )

        index.upsert(
            vectors=records,
            namespace=namespace
        )

        new_vectors += len(records)

    # Rebuild local BM25 index
    build_keyword_index(namespace, chunks)

    total_vectors = new_vectors + cached_vectors

    print("\n========== INDEXING SUMMARY ==========")
    print(f"Total chunks: {total_vectors}")
    print(f"Cached embeddings: {cached_vectors}")
    print(f"New embeddings: {new_vectors}")

    print(
        f"Cache hit rate: "
        f"{cached_vectors / total_vectors * 100:.2f}%"
    )

    print("======================================")

    return {
        "index": index,
        "embeddings_model": embeddings_model,
        "snapshot_id": snapshot_id,
        "total_vectors": total_vectors,
        "cached_vectors": cached_vectors,
        "new_vectors": new_vectors
    }


def search_code(
    vector_store,
    owner,
    repo,
    question,
    provider,
    snapshot_id,
    top_k=6
):

    namespace = namespace_for(
        owner,
        repo,
        provider,
        snapshot_id
    )

    docs = hybrid_search(
        vector_store=vector_store,
        namespace=namespace,
        question=question,
        top_k=top_k
    )

    return docs