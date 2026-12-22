import pytest
from unittest.mock import MagicMock
from core.vector_store import _get_index

def test_reuse_existing_index():

    # Arrange
    pc = MagicMock()

#crate fake pinecone client
    existing_index = MagicMock()
    existing_index.name = "repo-gpt"

    pc.list_indexes.return_value.indexes = [existing_index]

    pc.describe_index.return_value.dimension = 1536

    # Act - execute
    result = _get_index(pc, "repo-gpt", 1536)

    # Assert
    pc.Index.assert_called_once_with("repo-gpt")
    pc.create_index.assert_not_called()
    pc.delete_index.assert_not_called()

    assert result is pc.Index.return_value



def test_dimension_mismatch():

    # Arrange
    pc = MagicMock()

    existing_index = MagicMock()
    existing_index.name = "repo-gpt"

    pc.list_indexes.return_value.indexes = [existing_index]

    pc.describe_index.return_value.dimension = 1536

    # Act and Assert
    with pytest.raises(ValueError, match="dimension mismatch"):
        _get_index(pc, "repo-gpt", 3072)

    pc.delete_index.assert_not_called()
    pc.create_index.assert_not_called()
    pc.Index.assert_not_called()    

def test_create_new_index():

    # Arrange
    pc = MagicMock()

    # Simulate no existing indexes
    pc.list_indexes.return_value.indexes = []

    # Simulate index becoming ready immediately
    pc.describe_index.return_value.status.ready = True

    # Act
    result = _get_index(pc, "repo-gpt", 1536)

    # Assert
    pc.create_index.assert_called_once()

    kwargs = pc.create_index.call_args.kwargs

    assert kwargs["name"] == "repo-gpt"
    assert kwargs["dimension"] == 1536
    assert kwargs["metric"] == "cosine"

    pc.delete_index.assert_not_called()
    pc.Index.assert_called_once_with("repo-gpt")

    assert result is pc.Index.return_value    