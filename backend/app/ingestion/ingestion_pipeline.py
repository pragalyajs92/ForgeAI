
from pathlib import Path

from backend.app.ingestion.document_loader import (
    load_document,
    SUPPORTED_FORMATS
)
from backend.app.ingestion.chunker import chunk_text
from backend.app.ingestion.embeddings import EmbeddingService
from backend.app.ingestion.vector_store import VectorStore


class IngestionPipeline:

    def __init__(self):
        self.embedding_service = EmbeddingService()
        self.vector_store = VectorStore()

    def ingest_file(
        self,
        file_path: str,
        chunk_size: int = 500,
        overlap: int = 100
    ) -> dict:

        # 1. Load document
        document = load_document(file_path)

        # 2. Split document into chunks
        chunks = chunk_text(
            document["content"],
            chunk_size=chunk_size,
            overlap=overlap
        )

        if not chunks:
            raise ValueError("No chunks generated from document.")

        # 3. Generate embeddings
        texts = [chunk["content"] for chunk in chunks]

        embeddings = self.embedding_service.generate_embeddings(
            texts
        )

        # 4. Store chunks and embeddings
        stored_count = self.vector_store.add_documents(
            chunks=chunks,
            embeddings=embeddings,
            filename=document["filename"]
        )

        return {
            "filename": document["filename"],
            "chunks_created": len(chunks),
            "chunks_stored": stored_count,
            "status": "success"
        }

    def ingest_directory(
        self,
        directory_path: str,
        chunk_size: int = 500,
        overlap: int = 100
    ) -> list:

        directory = Path(directory_path)

        if not directory.exists() or not directory.is_dir():
            raise FileNotFoundError(
                f"Directory not found: {directory}"
            )

        results = []

        for file_path in directory.iterdir():

            if (
                file_path.is_file()
                and file_path.suffix.lower() in SUPPORTED_FORMATS
            ):
                result = self.ingest_file(
                    file_path=str(file_path),
                    chunk_size=chunk_size,
                    overlap=overlap
                )

                results.append(result)

        return results
