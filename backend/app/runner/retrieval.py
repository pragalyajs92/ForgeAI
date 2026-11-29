
from backend.app.ingestion.embeddings import EmbeddingService
from backend.app.ingestion.vector_store import VectorStore


class RetrievalEngine:

    def __init__(self):
        self.embedding_service = EmbeddingService()
        self.vector_store = VectorStore()

    def retrieve(
        self,
        query: str,
        top_k: int = 3,
        filenames: list = None
    ):

        if not query or not query.strip():
            raise ValueError("Query cannot be empty.")

        if not isinstance(top_k, int) or isinstance(top_k, bool) or top_k < 1:
            raise ValueError("top_k must be a positive integer.")

        query_embedding = (
            self.embedding_service.generate_embedding(query)
        )

        # Restrict retrieval to the agent's assigned documents.
        where = None

        if filenames:
            where = {
                "filename": {
                    "$in": filenames
                }
            }

        results = self.vector_store.search(
            query_embedding,
            n_results=top_k,
            where=where
        )

        retrieved_documents = []

        if not results or not results.get("documents"):
            return retrieved_documents

        documents = results["documents"][0]
        metadatas = results["metadatas"][0]
        distances = results["distances"][0]

        for document, metadata, distance in zip(
            documents, metadatas, distances
        ):
            retrieved_documents.append({
                "content": document,
                "metadata": metadata,
                "distance": distance
            })

        return retrieved_documents
