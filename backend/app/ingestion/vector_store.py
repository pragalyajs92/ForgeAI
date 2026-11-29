
import chromadb

from backend.app.core.config import PROJECT_ROOT


DB_PATH = PROJECT_ROOT / "chroma_db"


class VectorStore:

    def __init__(self):
        self.client = chromadb.PersistentClient(
            path=str(DB_PATH)
        )

        self.collection = self.client.get_or_create_collection(
            name="forgeai_documents",
            metadata={"hnsw:space": "cosine"}
        )

    def add_documents(self, chunks, embeddings, filename):

        if len(chunks) != len(embeddings):
            raise ValueError("Chunks and embeddings must match.")

        if not chunks:
            raise ValueError("No chunks to store.")

        ids = []
        documents = []
        metadatas = []

        for index, chunk in enumerate(chunks):
            ids.append(f"{filename}_{chunk['chunk_id']}")
            documents.append(chunk["content"])

            metadatas.append({
                "filename": filename,
                "chunk_id": chunk["chunk_id"],
                "start_word": chunk["start_word"],
                "end_word": chunk["end_word"]
            })

        self.collection.upsert(
            ids=ids,
            documents=documents,
            embeddings=embeddings,
            metadatas=metadatas
        )

        return len(ids)

    def search(
        self,
        query_embedding,
        n_results=3,
        where=None
    ):

        if self.collection.count() == 0:
            return []

        query_options = {
            "query_embeddings": [query_embedding],
            "n_results": min(
                n_results,
                self.collection.count()
            )
        }

        if where:
            query_options["where"] = where

        results = self.collection.query(**query_options)

        return results
