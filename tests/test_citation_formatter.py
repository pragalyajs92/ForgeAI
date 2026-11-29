
from backend.app.tools.basic_tools import document_search
from backend.app.tools.citation_formatter import citation_formatter

try:
    print("STEP 1: SEARCHING DOCUMENTS...\n")

    results = document_search(
        "How does machine learning help doctors detect diseases?"
    )

    print("STEP 2: FORMATTING CITATIONS...\n")

    citations = citation_formatter(results)

    print("CITED PASSAGES")
    print("=" * 40)

    for passage in citations["cited_passages"]:
        print(f"\n{passage['citation']} {passage['content']}")
        print("Source:", passage["source"])

    print("\nREFERENCES")
    print("=" * 40)

    for reference in citations["references"]:
        print(reference)

except Exception as error:
    print("CITATION TEST FAILED:")
    print(error)
