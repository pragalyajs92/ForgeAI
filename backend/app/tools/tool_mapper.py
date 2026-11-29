
from backend.app.tools.tool_registry import ToolRegistry


# Exact factory tool names are preferred.
# Legacy aliases are retained for compatibility.
TOOL_MAPPING = {
    "csvlookup": "csv_lookup",
    "calculator": "calculator",
    "currentdate": "current_date",
    "weatherlookup": "weather_lookup",
    "documentsearch": "document_search",
    "semanticsearcher": "document_search",
    "textsummarizer": "text_summarizer",
    "summarizer": "text_summarizer",
    "citationformatter": "citation_formatter",
}


def create_agent_registry(
    agent_spec: dict,
    base_registry: ToolRegistry
):
    """
    Create a restricted registry containing only the tools
    assigned to a generated agent.
    """

    if not isinstance(agent_spec, dict):
        raise ValueError("Agent specification must be a dictionary.")

    if not isinstance(base_registry, ToolRegistry):
        raise ValueError("A valid base ToolRegistry is required.")

    agent_registry = ToolRegistry()
    unavailable_tools = []

    required_tools = agent_spec.get("tools_required", [])

    if not isinstance(required_tools, list):
        raise ValueError("tools_required must be a list.")

    for required_tool in required_tools:

        if not isinstance(required_tool, dict):
            unavailable_tools.append(str(required_tool))
            continue

        generated_name = required_tool.get("name", "")

        if not isinstance(generated_name, str) or not generated_name.strip():
            unavailable_tools.append(str(generated_name))
            continue

        lookup_name = (
            generated_name
            .replace("_", "")
            .replace("-", "")
            .replace(" ", "")
            .lower()
        )

        actual_name = TOOL_MAPPING.get(lookup_name, generated_name)

        try:
            tool = base_registry.get_tool(actual_name)

            if actual_name not in agent_registry.tools:
                agent_registry.register(
                    actual_name,
                    tool.description,
                    tool.function
                )

        except ValueError:
            unavailable_tools.append(generated_name)

    return agent_registry, unavailable_tools
