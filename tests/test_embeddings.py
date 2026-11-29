
from backend.app.ingestion.embeddings import EmbeddingService

service = EmbeddingService()

sentences = [
    "Artificial intelligence is transforming healthcare.",
    "Machine learning helps doctors diagnose diseases.",
    "The weather is sunny today."
]

embeddings = service.generate_embeddings(sentences)

print("EMBEDDINGS GENERATED SUCCESSFULLY!")

for index, embedding in enumerate(embeddings):
    print(f"\nSentence {index + 1}")
    print("Vector dimensions:", len(embedding))
    print("First 5 values:", embedding[:5])
