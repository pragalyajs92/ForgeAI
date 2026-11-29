
import json

from backend.app.generator.llm import generate_response
from backend.app.tools.tool_registry import ToolRegistry


class ToolSelector:

    def __init__(self, registry: ToolRegistry):
        self.registry = registry

    def select_tool(self, task: str) -> dict:

        if not task or not task.strip():
            raise ValueError("Task cannot be empty.")

        available_tools = self.registry.list_tools()

        prompt = f"""
You are ForgeAI's Tool Selection Engine.

AVAILABLE TOOLS:
{json.dumps(available_tools, indent=2)}

USER TASK AND INPUT:
{task}

Choose the most appropriate tool.

Return ONLY valid JSON:

{{
    "selected_tool": "tool_name",
    "reason": "Why this tool is appropriate",
    "arguments": {{
        "text": "actual input text supplied by the user"
    }}
}}

Rules:
- Select only a registered tool.
- Extract actual input data from the user's task.
- Never use placeholder values like "input text".
- Never invent missing input data.
- If no tool is suitable, return selected_tool as "none".
"""

        response = generate_response(prompt)
        result = json.loads(response)

        selected_tool = result.get("selected_tool")

        valid_names = {
            tool["name"] for tool in available_tools
        }

        if selected_tool != "none" and selected_tool not in valid_names:
            raise ValueError(
                f"Unknown tool selected: {selected_tool}"
            )

        if not isinstance(result.get("arguments"), dict):
            raise ValueError("Tool arguments must be a dictionary.")

        return result
