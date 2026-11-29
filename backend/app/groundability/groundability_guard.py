
import json

from backend.app.generator.llm import generate_response


class GroundabilityGuard:

    def check(self, requirements: dict, documents: list) -> dict:

        if not isinstance(requirements, dict):
            raise ValueError("Requirements must be a dictionary.")

        if not isinstance(documents, list):
            raise ValueError("Documents must be a list.")

        document_context = "\n\n".join(
            f"DOCUMENT: {doc['filename']}\nCONTENT:\n{doc['content']}"
            for doc in documents
        )

        requested_topics = requirements.get("must_answer_topics", [])

        prompt = f"""
You are ForgeAI's Groundability Guard.

Your task is to check whether the uploaded documents provide
evidence to support each topic the proposed agent must answer.

REQUIREMENTS:
{json.dumps(requirements, indent=2)}

UPLOADED DOCUMENTS:
{document_context if document_context else "No documents uploaded."}

REQUESTED TOPICS:
{json.dumps(requested_topics, indent=2)}

Rules:
1. Evaluate every requested topic separately.
2. A topic is supported only if the documents contain relevant evidence.
3. Do not use outside knowledge or assumptions.
4. Do not treat a document's filename as evidence.
5. Identify missing information clearly.
6. Do not invent policies or facts.
7. If documents are irrelevant, mark the relevant topics unsupported.
8. The agent must not be generated as an answerable agent if
   essential requested topics lack document support.

Return ONLY valid JSON in this exact structure:

{{
    "approved": false,
    "supported_topics": [],
    "unsupported_topics": [
        {{
            "topic": "",
            "reason": ""
        }}
    ],
    "missing_information": [],
    "recommendation": ""
}}
"""

        response = generate_response(prompt)

        try:
            result = json.loads(response)
        except json.JSONDecodeError as error:
            raise ValueError(
                f"Invalid groundability response: {error}"
            ) from error

        required_fields = [
            "approved",
            "supported_topics",
            "unsupported_topics",
            "missing_information",
            "recommendation"
        ]

        for field in required_fields:
            if field not in result:
                raise ValueError(f"Missing field: {field}")

        if not isinstance(result["approved"], bool):
            raise ValueError("approved must be a boolean.")

        if not isinstance(result["supported_topics"], list):
            raise ValueError("supported_topics must be a list.")

        if not isinstance(result["unsupported_topics"], list):
            raise ValueError("unsupported_topics must be a list.")

        if not isinstance(result["missing_information"], list):
            raise ValueError("missing_information must be a list.")

        # Fail closed: unsupported requested topics prevent approval.
        if result["unsupported_topics"]:
            result["approved"] = False

        return result
