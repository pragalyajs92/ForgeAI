
from backend.app.tools.tool_agent import ToolAgent
from backend.app.tools.default_tools import create_default_registry


registry = create_default_registry()

agent = ToolAgent(registry)


task = """
Search the uploaded documents for information about
how machine learning helps doctors detect diseases.
Use the document_search tool.
"""


try:
    print("FORGEAI TOOL AGENT STARTED...\n")

    result = agent.run(task)

    print("TOOL AGENT RESULT")
    print("=" * 45)

    print("\nStatus:", result["status"])

    print("\nSelected tool:")
    print(result["selection"]["selected_tool"])

    print("\nSelection reason:")
    print(result["selection"]["reason"])

    print("\nExecution result:")
    print(result["execution"])

except Exception as error:
    print("\nTOOL AGENT FAILED:")
    print(error)
