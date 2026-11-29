
import ast
import operator
import csv
import re
from datetime import date
from pathlib import Path


# --------------------------------------------------
# 1. CSV LOOKUP
# --------------------------------------------------

def csv_lookup(
    file_path: str,
    search_column: str,
    search_value: str
) -> list:

    path = Path(file_path)

    if not path.exists():
        raise FileNotFoundError(f"CSV file not found: {file_path}")

    results = []

    with path.open("r", encoding="utf-8-sig", newline="") as file:
        reader = csv.DictReader(file)

        if not reader.fieldnames or search_column not in reader.fieldnames:
            raise ValueError(f"Column '{search_column}' not found.")

        for row in reader:
            if row.get(search_column, "").strip().lower() == search_value.strip().lower():
                results.append(row)

    return results


# --------------------------------------------------
# 2. CALCULATOR
# --------------------------------------------------

OPERATORS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.Pow: operator.pow,
    ast.USub: operator.neg,
    ast.UAdd: operator.pos,
}


def calculator(expression: str):

    if not expression or not expression.strip():
        raise ValueError("Expression cannot be empty.")

    def evaluate(node):

        if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
            return node.value

        if isinstance(node, ast.BinOp) and type(node.op) in OPERATORS:
            return OPERATORS[type(node.op)](
                evaluate(node.left),
                evaluate(node.right)
            )

        if isinstance(node, ast.UnaryOp) and type(node.op) in OPERATORS:
            return OPERATORS[type(node.op)](evaluate(node.operand))

        raise ValueError("Unsupported mathematical expression.")

    tree = ast.parse(expression, mode="eval")
    return evaluate(tree.body)


# --------------------------------------------------
# 3. CURRENT DATE
# --------------------------------------------------

def current_date() -> str:
    return date.today().isoformat()


# --------------------------------------------------
# 4. TEXT SUMMARIZER
# --------------------------------------------------

def text_summarizer(text: str, max_sentences: int = 2) -> str:

    if not text or not text.strip():
        raise ValueError("Text cannot be empty.")

    if max_sentences < 1:
        raise ValueError("max_sentences must be at least 1.")

    sentences = re.split(r'(?<=[.!?])\s+', text.strip())
    sentences = [sentence.strip() for sentence in sentences if sentence.strip()]

    summary = sentences[:max_sentences]

    return " ".join(summary)


# --------------------------------------------------
# 5. WORD COUNTER
# --------------------------------------------------

def word_counter(text: str) -> dict:

    if text is None:
        raise ValueError("Text cannot be None.")

    words = re.findall(r"\b[\w'-]+\b", text)

    return {
        "word_count": len(words),
        "character_count": len(text),
        "character_count_without_spaces": len(re.sub(r"\s", "", text)),
        "sentence_count": len([
            sentence for sentence in re.split(r'[.!?]+', text)
            if sentence.strip()
        ])
    }


# --------------------------------------------------
# 6. DOCUMENT SEARCH PLACEHOLDER
# --------------------------------------------------

def document_search_placeholder(query: str = "", **kwargs) -> dict:

    if not query and not kwargs:
        raise ValueError("A search query is required.")

    return {
        "status": "placeholder",
        "message": (
            "Document search is not implemented in this basic tool. "
            "Use the ForgeAI RetrievalEngine for actual document search."
        ),
        "query": query
    }
