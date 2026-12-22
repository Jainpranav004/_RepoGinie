import json
import logging
import re
import sqlite3

from collections import OrderedDict
from threading import RLock
from langchain_core.documents import Document


logger = logging.getLogger(__name__)

_cache = OrderedDict()
_lock = RLock()

MAX_SNAPSHOTS = 3
MAX_SOURCE_BYTES = 8_000_000
RRF_K = 60


# Tokenize normal text, snake_case and camelCase identifiers
def _terms(text: str):

    for word in re.findall(r"[^\W_]+(?:_[^\W_]+)*", text):

        yield word.lower()

        parts = re.sub(
            r"([a-z0-9])([A-Z])",
            r"\1 \2",
            word
        ).replace("_", " ").split()

        if len(parts) > 1:

            yield from (
                part.lower()
                for part in parts
            )


# Build in-memory BM25 keyword index
def build_keyword_index(namespace: str, chunks: list[dict]):

    total_bytes = sum(
        len(chunk["text"].encode("utf-8"))
        for chunk in chunks
    )

    if total_bytes > MAX_SOURCE_BYTES:

        logger.warning(
            "Keyword index skipped: snapshot exceeds cache limit"
        )

        return

    db = None

    try:

        db = sqlite3.connect(
            ":memory:",
            check_same_thread=False
        )

        db.execute("PRAGMA temp_store=MEMORY")

        db.execute("""
            CREATE VIRTUAL TABLE code USING fts5(
                symbol,
                path,
                terms,
                record UNINDEXED,
                tokenize = "unicode61 tokenchars '_'"
            )
        """)

        with db:

            for i, chunk in enumerate(chunks):

                metadata = chunk["metadata"]

                db.execute(
                    """
                    INSERT INTO code(
                        rowid,
                        symbol,
                        path,
                        terms,
                        record
                    )
                    VALUES (?, ?, ?, ?, ?)
                    """,
                    (
                        i + 1,
                        " ".join(
                            _terms(metadata.get("symbol", ""))
                        ),
                        " ".join(
                            _terms(metadata["path"])
                        ),
                        " ".join(
                            _terms(chunk["text"])
                        ),
                        json.dumps(
                            chunk,
                            ensure_ascii=False
                        )
                    )
                )

    except sqlite3.Error:

        if db is not None:
            db.close()

        logger.warning(
            "Keyword indexing unavailable. Using semantic search."
        )

        return

    # Thread-safe cache management
    with _lock:

        previous = _cache.pop(namespace, None)

        if previous is not None:
            previous.close()

        _cache[namespace] = db

        # Remove least recently used snapshots
        while len(_cache) > MAX_SNAPSHOTS:

            _, old_db = _cache.popitem(last=False)

            old_db.close()


# Retrieve relevant chunks using BM25
def _keyword_hits(
    namespace: str,
    question: str,
    limit: int
):

    tokens = list(
        dict.fromkeys(_terms(question))
    )[:32]

    if not tokens:
        return []

    expression = " OR ".join(
        f'"{token}"'
        for token in tokens
    )

    with _lock:

        db = _cache.get(namespace)

        if db is None:
            return []

        _cache.move_to_end(namespace)

        try:

            rows = db.execute(
                """
                SELECT rowid, record
                FROM code
                WHERE code MATCH ?
                ORDER BY
                    bm25(code, 5.0, 2.0, 1.0),
                    rowid
                LIMIT ?
                """,
                (expression, limit)
            ).fetchall()

        except sqlite3.Error:

            logger.warning(
                "Keyword search unavailable. Using semantic search."
            )

            return []

    return [
        (
            str(row_id - 1),
            json.loads(record)
        )
        for row_id, record in rows
    ]


# Combine semantic search and BM25 using Reciprocal Rank Fusion
def hybrid_search(
    vector_store: dict,
    namespace: str,
    question: str,
    top_k: int = 6
) -> list[Document]:

    limit = max(12, top_k * 2)

    embeddings_model = vector_store["embeddings_model"]

    index = vector_store["index"]

    # Generate query embedding
    query_vector = embeddings_model.embed_query(
        question
    )

    # Dense semantic retrieval
    results = index.query(
        vector=query_vector,
        namespace=namespace,
        top_k=limit,
        include_metadata=True
    )

    scores = {}
    chunks = {}

    # Calculate semantic RRF scores
    for rank, hit in enumerate(results.matches, start=1):

        metadata = dict(hit.metadata or {})

        text = metadata.pop("text", "")

        if not text:
            continue

        key = str(hit.id)

        scores[key] = 1 / (RRF_K + rank)

        chunks[key] = {
            "text": text,
            "metadata": {
                **metadata,
                "score": hit.score
            }
        }

    # Sparse keyword retrieval
    keyword_results = _keyword_hits(
        namespace,
        question,
        limit
    )

    # Merge BM25 and semantic rankings
    for rank, (key, chunk) in enumerate(
        keyword_results,
        start=1
    ):

        scores[key] = (
            scores.get(key, 0)
            + 1 / (RRF_K + rank)
        )

        chunks.setdefault(key, chunk)

    # Sort by combined RRF score
    best_results = sorted(
        scores,
        key=lambda key: scores[key],
        reverse=True
    )[:top_k]

    # Convert results into LangChain Documents
    documents = []

    for key in best_results:

        document = Document(
            page_content=chunks[key]["text"],
            metadata={
                **chunks[key]["metadata"],
                "rrf_score": scores[key]
            }
        )

        documents.append(document)

    return documents