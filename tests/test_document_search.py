
from backend.app.tools.basic_tools import document_search

query = "How does machine learning help doctors?"

try:
    print("SEARCHING UPLOADED DOCUMENTS...\n")

    results = document_search(query, top_k=2)

    print("DOCUMENT SEARCH RESULTS")
    print("=" * 45)

    for index, result in enumerate(results, start=1):
        print(f"\nResult {index}")
        print("Source:", result["source"])
        print("Distance:", result["distance"])
        print("Content:", result["content"])

    print("\nDOCUMENT SEARCH TOOL WORKING!")

except Exception as error:
    print("\nDOCUMENT SEARCH FAILED:")
    print(error)


