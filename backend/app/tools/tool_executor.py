
import inspect

from backend.app.tools.tool_registry import ToolRegistry


class ToolExecutor:

    def __init__(self, registry: ToolRegistry):
        self.registry = registry

    def execute_tool(
        self,
        tool_name: str,
        arguments: dict
    ) -> dict:

        if not isinstance(arguments, dict):
            raise ValueError("Tool arguments must be a dictionary.")

        try:
            tool = self.registry.get_tool(tool_name)

            # Validate arguments against the function signature
            signature = inspect.signature(tool.function)
            signature.bind(**arguments)

            # Execute only registered tools
            result = self.registry.execute(
                tool_name,
                **arguments
            )

            return {
                "tool": tool_name,
                "status": "success",
                "result": result
            }

        except Exception as error:
            return {
                "tool": tool_name,
                "status": "failed",
                "error": str(error)
            }
