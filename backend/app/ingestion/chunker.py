
def chunk_text(
    text: str,
    chunk_size: int = 500,
    overlap: int = 100
) -> list:

    if not text or not text.strip():
        return []

    if chunk_size <= 0:
        raise ValueError("Chunk size must be positive.")

    if overlap < 0 or overlap >= chunk_size:
        raise ValueError(
            "Overlap must be non-negative and smaller than chunk size."
        )

    words = text.split()
    chunks = []

    start = 0
    chunk_id = 0

    while start < len(words):
        end = min(start + chunk_size, len(words))

        chunk = " ".join(words[start:end])

        chunks.append({
            "chunk_id": chunk_id,
            "content": chunk,
            "start_word": start,
            "end_word": end
        })

        chunk_id += 1
        start += chunk_size - overlap

    return chunks
