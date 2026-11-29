
from backend.app.ingestion.document_loader import load_document
from backend.app.ingestion.chunker import chunk_text

document = load_document("data/sample.txt")

chunks = chunk_text(
    document["content"],
    chunk_size=20,
    overlap=5
)

print("CHUNKING SUCCESSFUL!")
print("Total chunks:", len(chunks))

for chunk in chunks:
    print("\nChunk ID:", chunk["chunk_id"])
    print("Content:", chunk["content"])
