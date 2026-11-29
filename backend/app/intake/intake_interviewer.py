
import json
from pathlib import Path

from backend.app.generator.llm import generate_response
from backend.app.ingestion.document_loader import load_document


SUPPORTED_FORMATS = {".pdf", ".docx", ".txt"}
MAX_QUESTIONS = 5
MAX_DOCUMENT_CHARS = 30000


class IntakeInterviewer:

    def inspect_documents(self, folder_path: str) -> list:
        """
        Inspect all supported documents in the given folder.
        """

        folder = Path(folder_path)

        if not folder.exists():
            raise FileNotFoundError(
                f"Document folder not found: {folder}"
            )

        if not folder.is_dir():
            raise ValueError("The provided path must be a folder.")

        documents = []

        for file_path in sorted(folder.rglob("*")):

            if not file_path.is_file():
                continue

            if file_path.suffix.lower() not in SUPPORTED_FORMATS:
                continue

            try:
                document = load_document(str(file_path))

                documents.append({
                    "filename": document["filename"],
                    "file_type": document["file_type"],
                    "character_count": document["character_count"],
                    "content": document["content"]
                })

            except (ValueError, FileNotFoundError) as error:
                print(
                    f"Skipping {file_path.name}: {error}"
                )

        return documents

    def generate_questions(
        self,
        brief: str,
        documents: list
    ) -> list:
        """
        Generate a maximum of five clarifying questions.
        """

        if not brief or not brief.strip():
            raise ValueError("Agent brief cannot be empty.")

        document_context = self._prepare_document_context(documents)

        prompt = f"""
You are ForgeAI's Intake Interviewer.

Your job is to understand what kind of AI agent
the requester wants to build.

USER BRIEF:
{brief}

AVAILABLE DOCUMENTS:
{document_context}

Identify important missing or ambiguous requirements.

Ask questions only when the answers would materially
change the agent's behaviour or configuration.

Focus on:
- Intended audience
- Scope of responsibilities
- Communication tone
- Topics the agent must answer
- Topics the agent must refuse
- Special operational constraints

Rules:
- Ask no more than 5 questions.
- Avoid asking for information already present in the brief
  or clearly supported by the documents.
- Do not ask unnecessary questions.
- Questions must be specific and easy to answer.
- Return an empty list if clarification is unnecessary.

Return ONLY valid JSON:

{{
    "questions": [
        "Question 1",
        "Question 2"
    ]
}}
"""

        response = generate_response(prompt)

        try:
            result = json.loads(response)
        except json.JSONDecodeError as error:
            raise ValueError(
                f"Invalid intake question response: {error}"
            ) from error

        questions = result.get("questions")

        if not isinstance(questions, list):
            raise ValueError("Questions must be returned as a list.")

        if not all(
            isinstance(question, str) and question.strip()
            for question in questions
        ):
            raise ValueError("Every question must be non-empty text.")

        return questions[:MAX_QUESTIONS]

    def build_requirements(
        self,
        brief: str,
        documents: list,
        answers: list
    ) -> dict:
        """
        Convert the brief, documents and user answers
        into a structured requirements document.
        """

        document_context = self._prepare_document_context(documents)

        prompt = f"""
You are ForgeAI's Requirements Architect.

Create a structured requirements document
for the AI agent described below.

USER BRIEF:
{brief}

DOCUMENT INVENTORY AND CONTENT:
{document_context}

USER'S CLARIFICATION ANSWERS:
{json.dumps(answers, indent=2)}

Produce exactly these fields:

{{
    "agent_name": "Descriptive agent name",
    "scope": [
        "What the agent is responsible for"
    ],
    "audience": "Intended users",
    "tone": "Communication style",
    "must_answer_topics": [
        "Topics the agent must handle"
    ],
    "must_refuse_topics": [
        "Topics or requests the agent must refuse"
    ],
    "constraints": [
        "Operational and behavioural constraints"
    ],
    "available_documents": [
        {{
            "filename": "document name",
            "relevance": "How it supports the agent"
        }}
    ],
    "unresolved_requirements": [
        "Important details that remain unclear"
    ]
}}

RULES:
- Use the brief and user answers as the source of requirements.
- Use the documents to understand available knowledge.
- Never invent document contents.
- Do not assume missing requirements.
- Put unclear requirements in unresolved_requirements.
- Distinguish what the agent should answer from what
  the documents can actually support.
- Do not silently promise unsupported capabilities.
- Return valid JSON only.
"""

        response = generate_response(prompt)

        try:
            requirements = json.loads(response)
        except json.JSONDecodeError as error:
            raise ValueError(
                f"Invalid requirements response: {error}"
            ) from error

        required_fields = [
            "agent_name",
            "scope",
            "audience",
            "tone",
            "must_answer_topics",
            "must_refuse_topics",
            "constraints",
            "available_documents",
            "unresolved_requirements"
        ]

        missing = [
            field for field in required_fields
            if field not in requirements
        ]

        if missing:
            raise ValueError(
                f"Requirements document is missing fields: {missing}"
            )

        return requirements

    @staticmethod
    def _prepare_document_context(documents: list) -> str:
        """
        Prepare document contents within a fixed character budget.
        """

        if not documents:
            return "No supported documents were found."

        remaining = MAX_DOCUMENT_CHARS
        sections = []

        for document in documents:

            content = document["content"]

            if remaining <= 0:
                break

            excerpt = content[:remaining]

            sections.append(
                f"DOCUMENT: {document['filename']}\n"
                f"TYPE: {document['file_type']}\n"
                f"CONTENT:\n{excerpt}"
            )

            remaining -= len(excerpt)

        return "\n\n".join(sections)
