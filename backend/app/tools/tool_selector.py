
import json
import inspect

from backend.app.generator.llm import generate_response
from backend.app.tools.tool_registry import ToolRegistry


class ToolSelector:

    def __init__(self, registry: ToolRegistry):
        self.registry = registry

    def select_tool(self, task: str) -> dict:

        if not isinstance(task, str) or not task.strip():
            raise ValueError("Task cannot be empty.")

        available_tools = self.registry.list_tools()

        if not available_tools:
            return {
                "selected_tool": "none",
                "reason": "No tools are assigned to this agent.",
                "arguments": {}
            }

        # Include actual function parameters so the model
        # knows which arguments each tool requires.
        tool_details = []

        for item in available_tools:

            tool = self.registry.get_tool(item["name"])
            signature = inspect.signature(tool.function)

            parameters = {}

            for name, parameter in signature.parameters.items():

                parameters[name] = {
                    "required": (
                        parameter.default is inspect.Parameter.empty
                        and parameter.kind not in (
                            inspect.Parameter.VAR_POSITIONAL,
                            inspect.Parameter.VAR_KEYWORD
                        )
                    ),
                    "type": (
                        str(parameter.annotation)
                        if parameter.annotation is not inspect.Parameter.empty
                        else "unspecified"
                    )
                }

            tool_details.append({
                "name": item["name"],
                "description": item["description"],
                "parameters": parameters
            })

        prompt = f"""
You are ForgeAI's Tool Selection Engine.

AVAILABLE TOOLS:
{json.dumps(tool_details, indent=2)}

USER TASK:
{task}

Your job is to decide whether a registered tool is genuinely
necessary to answer the user's task.

RULES:
- Select only one tool from AVAILABLE TOOLS.
- Select "none" if no tool is needed.
- Never select a tool unrelated to the user's task.
- Never invent tool names or arguments.
- Extract argument values from the user's task whenever possible.
- Never invent missing required argument values.
- If required arguments are missing, select "none".
- Use the exact parameter names shown in the tool definition.
- Do not claim that the tool has already been executed.

Return ONLY valid JSON in this structure:

{{
    "selected_tool": "tool_name_or_none",
    "reason": "short explanation",
    "arguments": {{}}
}}
"""

        response = generate_response(prompt)

        try:
            # Handle accidental Markdown JSON fences.
            cleaned = response.strip()

            if cleaned.startswith("```"):
                cleaned = cleaned.split("\n", 1)[1]
                cleaned = cleaned.rsplit("```", 1)[0].strip()

            result = json.loads(cleaned)

        except (json.JSONDecodeError, AttributeError) as error:
            raise ValueError(
                f"Invalid tool selection response: {error}"
            ) from error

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

        if not isinstance(result.get("reason"), str):
            raise ValueError("Tool selection reason must be a string.")

        if selected_tool == "none":
            result["arguments"] = {}

        return result
