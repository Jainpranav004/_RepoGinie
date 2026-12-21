from types import SimpleNamespace
from unittest.mock import Mock
from uuid import uuid4

from core.hybrid import (
    build_keyword_index,
    hybrid_search
)

from core.qa import (
    FALLBACK_ANSWER,
    append_citations,
    build_context
)


def test_retrieval_and_citations():

    namespace = uuid4().hex

    symbols = [
        "load_repo",
        "get_embeddings",
        "answer_question",
        "search_code"
    ]

    # Create sample repository chunks
    chunks = [
        {
            "text": f"def {name}(): pass",

            "metadata": {
                "owner": "demo",
                "repo": "sample",
                "commit_sha": "a" * 40,
                "path": "src/demo #1.py",
                "symbol": name,
                "start_line": i + 1,
                "end_line": i + 1,
            }
        }
        for i, name in enumerate(symbols)
    ]

    # Build actual BM25 index
    build_keyword_index(namespace, chunks)

    # Mock Pinecone and embeddings
    index = Mock()

    store = {
        "index": index,
        "embeddings_model": Mock()
    }

    store["embeddings_model"].embed_query.return_value = [
        0.2, 0.8
    ]

    ranks = []

    for target, name in enumerate(symbols):

        # Simulate semantic retrieval results
        index.query.return_value.matches = [
            SimpleNamespace(
                id=str(i),
                score=1 / (i + 1),
                metadata={
                    **chunk["metadata"],
                    "text": chunk["text"]
                }
            )
            for i, chunk in enumerate(chunks)
        ]

        question = f"Where is {name} defined?"

        docs = hybrid_search(
            vector_store=store,
            namespace=namespace,
            question=question,
            top_k=3
        )

        found = [
            doc.metadata["symbol"]
            for doc in docs
        ]

        # Check duplicate removal
        assert len(found) == len(set(found))

        # Calculate rank of expected result
        rank = (
            found.index(name) + 1
            if name in found
            else 0
        )

        ranks.append(rank)

        # Verify namespace isolation
        assert (
            index.query.call_args.kwargs["namespace"]
            == namespace
        )

        print(f"\nQuestion: {question}")
        print(f"Expected: {name}")
        print(f"Retrieved: {found}")
        print(f"Rank: {rank}")

    # Calculate Hit Rate@3
    hit_rate = sum(
        rank > 0 for rank in ranks
    ) / len(ranks)

    # Calculate Mean Reciprocal Rank@3
    mrr = sum(
        1 / rank
        for rank in ranks
        if rank > 0
    ) / len(ranks)

    print("\n----- SIMULATED RAG EVALUATION -----")

    print(f"Total Questions: {len(ranks)}")
    print(f"Hit Rate@3: {hit_rate:.2%}")
    print(f"MRR@3: {mrr:.3f}")

    # Expected ranking for this controlled dataset
    assert ranks == [1, 1, 1, 1]

    # Test duplicate context removal
    _, links = build_context([
        docs[0],
        docs[0]
    ])

    assert list(links) == ["S1"]

    # Test valid citations
    answer = append_citations(
        "Search functionality is implemented here [S1] [S1]",
        links
    )

    # Verify duplicate source links are removed
    assert answer.count("https://github.com/") == 1

    # Verify commit-specific URL and line numbers
    assert (
        "/blob/"
        + "a" * 40
        + "/src/demo%20%231.py#L4-L4"
    ) in answer

    # Test insufficient context
    assert append_citations(
        "INSUFFICIENT_CONTEXT",
        links
    ) == FALLBACK_ANSWER

    # Test missing citations
    assert append_citations(
        "An answer without supporting evidence",
        links
    ) == FALLBACK_ANSWER

    # Test invalid citations
    assert append_citations(
        "Unknown function [S99]",
        links
    ) == FALLBACK_ANSWER