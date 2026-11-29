
from backend.app.generator.llm import generate_response
from backend.app.runner.retrieval import RetrievalEngine


class GroundedAnswerGenerator:

    def __init__(self):
        self.retrieval_engine = RetrievalEngine()

    def answer(self, question: str) -> dict:

        if not question or not question.strip():
            raise ValueError("Question cannot be empty.")

        sources = self.retrieval_engine.retrieve(
            question,
            top_k=3
        )

        if not sources:
            return {
                "answer": "I could not find relevant information in the uploaded documents.",
                "sources": [],
                "grounded": False
            }

        context = "\n\n".join(
            [
                f"Source: {item['metadata']['filename']}\n"
                f"Content: {item['content']}"
                for item in sources
            ]
        )

        prompt = f"""
You are ForgeAI, a document-grounded AI assistant.

Answer the user's question using ONLY the supplied context.

Rules:
1. Do not invent facts.
2. If the context does not contain the answer, say so.
3. Clearly distinguish facts from uncertainty.
4. Keep the answer concise and useful.
5. Cite sources using their filenames.

CONTEXT:
{context}

QUESTION:
{question}

ANSWER:
"""

        response = generate_response(prompt)

        return {
            "answer": response,
            "sources": [
                item["metadata"]["filename"]
                for item in sources
            ],
            "grounded": True
        }

