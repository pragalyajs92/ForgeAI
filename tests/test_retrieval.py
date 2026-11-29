
from backend.app.runner.retrieval import RetrievalEngine

engine = RetrievalEngine()

query = "How does machine learning help doctors?"

try:
    results = engine.retrieve(query, top_k=2)

    print("RETRIEVAL SUCCESSFUL!")
    print("Query:", query)

    for index, result in enumerate(results, start=1):
        print(f"\nResult {index}")
        print("Source:", result["metadata"]["filename"])
        print("Distance:", result["distance"])
        print("Content:", result["content"])

except Exception as error:
    print("RETRIEVAL FAILED:", error)
