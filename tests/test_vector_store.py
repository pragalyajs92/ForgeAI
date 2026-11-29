
from backend.app.ingestion.document_loader import load_document
from backend.app.ingestion.chunker import chunk_text
from backend.app.ingestion.embeddings import EmbeddingService
from backend.app.ingestion.vector_store import VectorStore


# Load document
document = load_document("data/sample.txt")

# Split into chunks
chunks = chunk_text(
    document["content"],
    chunk_size=20,
    overlap=5
)

# Generate embeddings
embedding_service = EmbeddingService()

texts = [chunk["content"] for chunk in chunks]

embeddings = embedding_service.generate_embeddings(texts)

# Store in ChromaDB
vector_store = VectorStore()

stored_count = vector_store.add_documents(
    chunks,
    embeddings,
    document["filename"]
)

print("DOCUMENTS STORED SUCCESSFULLY!")
print("Total stored chunks:", stored_count)

# Test semantic search
query = "How is artificial intelligence used in medicine?"

query_embedding = embedding_service.generate_embedding(query)

results = vector_store.search(
    query_embedding,
    n_results=2
)

print("\nSEMANTIC SEARCH RESULTS:\n")

for content in results["documents"][0]:
    print("-", content)
