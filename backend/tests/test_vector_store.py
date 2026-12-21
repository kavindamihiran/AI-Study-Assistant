from __future__ import annotations

import unittest
from unittest.mock import MagicMock, patch

try:
    from pinecone.errors import ForbiddenError, NotFoundError
    from pinecone.models.vectors.responses import QueryResponse
    from pinecone.models.vectors.vector import ScoredVector
except ImportError:
    QueryResponse = None

from app.rag.vector_store import PineconeVectorStore, VectorMatch


@unittest.skipIf(QueryResponse is None, "the pinecone extra is not installed")
class PineconeVectorStoreTests(unittest.TestCase):
    def setUp(self) -> None:
        with patch("pinecone.Pinecone") as client:
            self.index = MagicMock()
            client.return_value.index.return_value = self.index
            self.store = PineconeVectorStore(
                api_key="test-key",
                index_host="https://index.example",
                namespace="test",
            )
        client.return_value.index.assert_called_once_with(
            host="https://index.example"
        )

    def test_query_maps_matches_including_zero_scores(self) -> None:
        self.index.query.return_value = QueryResponse(
            matches=[
                ScoredVector(id="chunk-1", score=0.9),
                ScoredVector(id="chunk-2", score=0.0),
            ]
        )

        matches = self.store.query([0.1, 0.2], document_ids=["doc-1"], limit=2)

        self.assertEqual(
            matches,
            [VectorMatch("chunk-1", 0.9), VectorMatch("chunk-2", 0.0)],
        )
        self.assertEqual(
            self.index.query.call_args.kwargs["filter"],
            {"document_id": {"$in": ["doc-1"]}},
        )

    def test_query_returns_nothing_when_there_are_no_matches(self) -> None:
        self.index.query.return_value = QueryResponse(matches=[])

        self.assertEqual(
            self.store.query([0.1, 0.2], document_ids=None, limit=2), []
        )

    def test_deleting_from_a_missing_namespace_succeeds(self) -> None:
        self.index.delete.side_effect = NotFoundError("Namespace not found")

        self.store.delete_document("doc-1")

        self.index.delete.assert_called_once()

    def test_delete_still_reports_other_failures(self) -> None:
        self.index.delete.side_effect = ForbiddenError("Forbidden")

        with self.assertRaises(ForbiddenError):
            self.store.delete_document("doc-1")

    def test_existing_ids_reports_stored_vectors(self) -> None:
        self.index.fetch.return_value.vectors = {"chunk-1": object()}

        self.assertEqual(
            self.store.existing_ids(["chunk-1", "chunk-2"]), {"chunk-1"}
        )

    def test_existing_ids_is_empty_when_the_namespace_is_missing(self) -> None:
        self.index.fetch.side_effect = NotFoundError("Namespace not found")

        self.assertEqual(self.store.existing_ids(["chunk-1"]), set())


if __name__ == "__main__":
    unittest.main()
