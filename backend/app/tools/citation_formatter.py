
def citation_formatter(search_results: list) -> dict:
    """
    Formats source references from document-search results.
    Uses filenames only; does not invent page numbers.
    """

    if not isinstance(search_results, list) or not search_results:
        raise ValueError("Search results must be a non-empty list.")

    references = []
    seen_sources = set()
    cited_passages = []

    for result in search_results:
        if not isinstance(result, dict):
            continue

        source = result.get("source")
        content = result.get("content")

        if not source or not content:
            continue

        if source not in seen_sources:
            seen_sources.add(source)

            references.append({
                "reference_id": len(references) + 1,
                "source": source
            })

        reference_id = next(
            ref["reference_id"]
            for ref in references
            if ref["source"] == source
        )

        cited_passages.append({
            "content": content,
            "citation": f"[{reference_id}]",
            "source": source
        })

    if not references:
        raise ValueError("No valid source references found.")

    reference_list = [
        f"[{ref['reference_id']}] {ref['source']}"
        for ref in references
    ]

    return {
        "cited_passages": cited_passages,
        "references": reference_list
    }
