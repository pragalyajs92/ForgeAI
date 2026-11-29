
from dataclasses import dataclass
from typing import Callable, Any


@dataclass
class Tool:
    name: str
    description: str
    function: Callable[..., Any]


class ToolRegistry:

    def __init__(self):
        self.tools = {}

    def register(
        self,
        name: str,
        description: str,
        function: Callable[..., Any]
    ):

        if not name or not name.strip():
            raise ValueError("Tool name cannot be empty.")

        if not callable(function):
            raise ValueError("Tool function must be callable.")

        if name in self.tools:
            raise ValueError(f"Tool '{name}' already exists.")

        self.tools[name] = Tool(
            name=name,
            description=description,
            function=function
        )

    def get_tool(self, name: str) -> Tool:

        if name not in self.tools:
            raise ValueError(f"Tool '{name}' not found.")

        return self.tools[name]

    def list_tools(self) -> list:

        return [
            {
                "name": tool.name,
                "description": tool.description
            }
            for tool in self.tools.values()
        ]

    def execute(self, name: str, **kwargs):

        tool = self.get_tool(name)

        return tool.function(**kwargs)
