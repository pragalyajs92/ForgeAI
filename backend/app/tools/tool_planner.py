
import json
import inspect

from backend.app.generator.llm import generate_response
from backend.app.tools.tool_registry import ToolRegistry


class ToolPlanner:

    def __init__(self, registry: ToolRegistry):
        self.registry = registry

    def create_plan(self, task: str) -> list:

        if not task or not task.strip():
            raise ValueError("Task cannot be empty.")

        available_tools = self.registry.list_tools()

        # Get actual function signatures for every available tool.
        tool_schemas = []

        for tool_info in available_tools:
            tool = self.registry.get_tool(tool_info["name"])

            signature = inspect.signature(tool.function)

            parameters = []

            for name, parameter in signature.parameters.items():
                parameters.append({
                    "name": name,
                    "required": parameter.default == inspect.Parameter.empty,
                    "type": (
                        parameter.annotation.__name__
                        if parameter.annotation != inspect.Parameter.empty
                        and hasattr(parameter.annotation, "__name__")
                        else "unspecified"
                    )
                })

            tool_schemas.append({
                "name": tool_info["name"],
                "description": tool_info["description"],
                "parameters": parameters
            })

        prompt = f"""
You are ForgeAI's Runtime Tool Planning Engine.

Your job is to create the smallest valid execution plan
needed to complete the user's task.

AVAILABLE TOOLS AND THEIR PARAMETERS:
{json.dumps(tool_schemas, indent=2)}

USER TASK:
{task}

Return ONLY valid JSON in this format:

{{
    "steps": [
        {{
            "step": 1,
            "tool": "calculator",
            "purpose": "Calculate the requested value",
            "arguments": {{
                "expression": "10 + 5"
            }}
        }}
    ]
}}

RULES:

1. Use only tools listed in AVAILABLE TOOLS.

2. Use only the exact parameter names provided for each tool.

3. Include every required parameter.

4. Do not invent missing information, file paths, coordinates,
   or other argument values.

5. Use "$user_task" when a tool parameter should receive
   the original user task.

6. Use "$previous_result" when a parameter should receive
   the output of the preceding tool.

7. For tools requiring no parameters, use an empty arguments object.

8. Select only tools genuinely necessary for the task.

9. Do not select a tool just because it is available.

10. Return an empty steps list if no available tool is needed
    or the required information is unavailable.

11. Use at most 5 steps.

12. Every step must have a unique sequential step number,
    a purpose, a tool name, and an arguments object.

13. Do not claim that any tool has already been executed.

Return JSON only. Do not include Markdown.
"""

        response = generate_response(prompt)

        try:
            result = json.loads(response)

        except json.JSONDecodeError as error:
            raise ValueError(
                f"Invalid planner response: {error}"
            ) from error

        if not isinstance(result, dict):
            raise ValueError("Planner response must be a JSON object.")

        steps = result.get("steps")

        if not isinstance(steps, list):
            raise ValueError("Planner must return a steps list.")

        if len(steps) > 5:
            raise ValueError("Plan cannot contain more than 5 steps.")

        valid_tools = {
            tool["name"] for tool in available_tools
        }

        for index, step in enumerate(steps, start=1):

            if not isinstance(step, dict):
                raise ValueError("Each plan step must be an object.")

            if step.get("step") != index:
                raise ValueError("Plan steps must be sequential.")

            tool_name = step.get("tool")

            if tool_name not in valid_tools:
                raise ValueError(
                    f"Unknown tool in plan: {tool_name}"
                )

            if not isinstance(step.get("purpose"), str) or not step["purpose"].strip():
                raise ValueError("Each step needs a purpose.")

            arguments = step.get("arguments")

            if not isinstance(arguments, dict):
                raise ValueError("Tool arguments must be a dictionary.")

            tool = self.registry.get_tool(tool_name)
            signature = inspect.signature(tool.function)

            # Validate the argument names and required parameters.
            try:
                for name, value in arguments.items():
                    if value in ("$user_task", "$previous_result"):
                        continue

                    if name not in signature.parameters:
                        raise ValueError(
                            f"Unexpected argument '{name}' for tool '{tool_name}'."
                        )

                required_parameters = [
                    name
                    for name, parameter in signature.parameters.items()
                    if parameter.default == inspect.Parameter.empty
                ]

                missing_parameters = [
                    name
                    for name in required_parameters
                    if name not in arguments
                ]

                if missing_parameters:
                    raise ValueError(
                        f"Missing required arguments for {tool_name}: "
                        f"{missing_parameters}"
                    )

                signature.bind(
                    **{
                        name: "validation_placeholder"
                        if value in ("$user_task", "$previous_result")
                        else value
                        for name, value in arguments.items()
                    }
                )

            except TypeError as error:
                raise ValueError(
                    f"Invalid arguments for {tool_name}: {error}"
                ) from error

            if index > 1:
                for value in arguments.values():
                    if value == "$previous_result":
                        break
                else:
                    # Independent steps are also allowed.
                    pass

        return steps
