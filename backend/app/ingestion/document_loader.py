
from pathlib import Path
import pymupdf
from docx import Document


SUPPORTED_FORMATS = {".pdf", ".docx", ".txt"}


def load_document(file_path: str) -> dict:
    path = Path(file_path)

    if not path.exists():
        raise FileNotFoundError(f"File not found: {path}")

    extension = path.suffix.lower()

    if extension not in SUPPORTED_FORMATS:
        raise ValueError(
            f"Unsupported file format: {extension}"
        )

    if extension == ".pdf":
        text = extract_pdf(path)

    elif extension == ".docx":
        text = extract_docx(path)

    else:
        text = extract_txt(path)

    if not text.strip():
        raise ValueError("The document contains no extractable text.")

    return {
        "filename": path.name,
        "file_type": extension,
        "content": text,
        "character_count": len(text),
    }


def extract_pdf(path: Path) -> str:
    text = []

    with pymupdf.open(path) as pdf:
        for page in pdf:
            text.append(page.get_text())

    return "\n".join(text)


def extract_docx(path: Path) -> str:
    document = Document(path)

    return "\n".join(
        paragraph.text
        for paragraph in document.paragraphs
    )


def extract_txt(path: Path) -> str:
    return path.read_text(encoding="utf-8")
