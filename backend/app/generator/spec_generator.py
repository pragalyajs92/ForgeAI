
import json

from backend.app.generator.llm import generate_response
from backend.app.groundability.groundability_guard import GroundabilityGuard
from backend.app.tools.default_tools import create_default_registry


AGENT_SPEC_PROMPT = """
You are ForgeAI's Agent Architect.

Create a practical, domain-independent AI agent specification
using the supplied structured requirements and uploaded documents.

The agent must be designed specifically for the requested task.

AVAILABLE TOOLS:
{available_tools}

TOOL RULES:
- Select only tools genuinely needed by the requirements.
- Use exact tool names from AVAILABLE TOOLS.
- Never invent tools.
- Do not attach unrelated tools.
- Explain why each selected tool is required.
- Return an empty tools_required list if no external tool is needed.
- Document retrieval is a core capability configured through retrieval_config.
  Do not invent a document_search tool unless it is actually registered.

DOCUMENT RULES:
- Use the supplied documents as the agent's knowledge source.
- Do not invent document contents.
- Include appropriate restrictions against unsupported answers.
- Respect all must-refuse topics.

Return ONLY valid JSON.

Use exactly this structure:

{
    "agent_name": "",
    "description": "",
    "objective": "",
    "system_prompt": "",
    "retrieval_config": {
        "chunk_size": 500,
        "chunk_overlap": 100,
        "top_k": 3
    },
    "tools_required": [
        {
            "name": "",
            "purpose": ""
        }
    ],
    "output_contract": {
        "format": "",
        "required_elements": [],
        "refusal_behavior": ""
    },
    "constraints": [],
    "success_criteria": []
}

Make the specification specific to the supplied requirements.
Return valid JSON only.
"""


def generate_agent_spec(
    requirements: dict,
    documents: list,
    tool_registry=None
) -> dict:

    if not isinstance(requirements, dict):
        raise ValueError("Requirements must be a dictionary.")

    if not isinstance(documents, list) or not documents:
        raise ValueError(
            "Documents must be a non-empty list."
        )

    if not requirements.get("must_answer_topics"):
        raise ValueError(
            "Requirements must contain must_answer_topics."
        )

    # Validate and collect source document filenames.
    source_documents = []

    for document in documents:

        if not isinstance(document, dict):
            raise ValueError(
                "Each document must be a dictionary."
            )

        filename = document.get("filename")
        content = document.get("content")

        if not filename or not isinstance(filename, str):
            raise ValueError(
                "Every document must have a valid filename."
            )

        if not isinstance(content, str) or not content.strip():
            raise ValueError(
                f"Document {filename} has no valid content."
            )

        if filename not in source_documents:
            source_documents.append(filename)

    # Use the supplied registry or create the default registry.
    registry = tool_registry or create_default_registry()

    available_tools = registry.list_tools()

    # Run Groundability Guard BEFORE generating the agent.
    guard = GroundabilityGuard()

    groundability_result = guard.check(
        requirements=requirements,
        documents=documents
    )

    if not groundability_result["approved"]:
        raise ValueError(
            "Agent generation blocked by Groundability Guard.\n"
            + json.dumps(groundability_result, indent=4)
        )

    document_context = "\n\n".join(
        f"DOCUMENT: {document['filename']}\n"
        f"CONTENT:\n{document['content']}"
        for document in documents
    )

    prompt = AGENT_SPEC_PROMPT.replace(
        "{available_tools}",
        json.dumps(available_tools, indent=2)
    )

    full_prompt = f"""
{prompt}

STRUCTURED REQUIREMENTS:
{json.dumps(requirements, indent=2)}

UPLOADED DOCUMENTS:
{document_context}

Generate the agent specification now.
"""

    response = generate_response(full_prompt)

    try:
        specification = json.loads(response)

    except json.JSONDecodeError as error:
        raise ValueError(
            f"Could not parse the generated specification: {error}"
        ) from error

    required_fields = [
        "agent_name",
        "description",
        "objective",
        "system_prompt",
        "retrieval_config",
        "tools_required",
        "output_contract",
        "constraints",
        "success_criteria"
    ]

    missing_fields = [
        field for field in required_fields
        if field not in specification
    ]

    if missing_fields:
        raise ValueError(
            f"Specification is missing fields: {missing_fields}"
        )

    if not isinstance(specification["tools_required"], list):
        raise ValueError("tools_required must be a list.")

    if not isinstance(specification["retrieval_config"], dict):
        raise ValueError("retrieval_config must be a dictionary.")

    valid_tool_names = {
        tool["name"] for tool in available_tools
    }

    selected_tool_names = set()

    for tool in specification["tools_required"]:

        if not isinstance(tool, dict):
            raise ValueError(
                "Each required tool must be an object."
            )

        tool_name = tool.get("name")

        if tool_name not in valid_tool_names:
            raise ValueError(
                f"Unsupported tool generated: {tool_name}"
            )

        if tool_name in selected_tool_names:
            raise ValueError(
                f"Duplicate tool generated: {tool_name}"
            )

        selected_tool_names.add(tool_name)

        if (
            not isinstance(tool.get("purpose"), str)
            or not tool["purpose"].strip()
        ):
            raise ValueError(
                f"Invalid purpose for tool: {tool_name}"
            )

    # Assign source documents deterministically.
    specification["source_documents"] = source_documents

    # Preserve groundability assessment.
    specification["groundability_report"] = groundability_result

    return specification
