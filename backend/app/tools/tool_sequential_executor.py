
import inspect
import json

from backend.app.tools.tool_registry import ToolRegistry


class ToolSequentialExecutor:

    def __init__(self, registry: ToolRegistry):
        self.registry = registry

    def _prepare_input(self, value):
        """Convert previous tool results into usable input."""

        if isinstance(value, str):
            return value

        if isinstance(value, (list, dict)):
            return json.dumps(
                value,
                indent=2,
                ensure_ascii=False
            )

        return str(value)

    def execute_plan(self, task: str, plan: list) -> dict:

        if not task or not task.strip():
            raise ValueError("Task cannot be empty.")

        if not isinstance(plan, list):
            raise ValueError("Plan must be a list.")

        if len(plan) > 5:
            raise ValueError("Plan cannot contain more than 5 steps.")

        previous_result = None
        execution_history = []

        for step in plan:

            tool_name = step["tool"]

            try:
                tool = self.registry.get_tool(tool_name)

                signature = inspect.signature(tool.function)

                arguments = step.get("arguments", {})

                if not isinstance(arguments, dict):
                    raise ValueError(
                        "Tool arguments must be a dictionary."
                    )

                # Resolve references to user input or previous results.
                resolved_arguments = {}

                for name, value in arguments.items():

                    if value == "$user_task":
                        resolved_arguments[name] = task

                    elif value == "$previous_result":
                        if previous_result is None:
                            raise ValueError(
                                "No previous result is available."
                            )

                        resolved_arguments[name] = self._prepare_input(
                            previous_result
                        )

                    else:
                        resolved_arguments[name] = value

                # Validate arguments against the actual function signature.
                signature.bind(**resolved_arguments)

                result = self.registry.execute(
                    tool_name,
                    **resolved_arguments
                )

                execution_history.append({
                    "step": step["step"],
                    "tool": tool_name,
                    "purpose": step["purpose"],
                    "status": "success",
                    "arguments": resolved_arguments,
                    "result": result
                })

                previous_result = result

            except Exception as error:

                execution_history.append({
                    "step": step.get("step"),
                    "tool": tool_name,
                    "status": "failed",
                    "error": str(error)
                })

                return {
                    "status": "failed",
                    "execution_history": execution_history,
                    "final_result": None
                }

        if not execution_history:
            return {
                "status": "no_steps",
                "execution_history": [],
                "final_result": None
            }

        return {
            "status": "success",
            "execution_history": execution_history,
            "final_result": previous_result
        }
