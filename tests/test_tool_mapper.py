
from backend.app.generator.spec_generator import generate_agent_spec
from backend.app.tools.default_tools import create_default_registry
from backend.app.tools.tool_mapper import create_agent_registry


idea = """
Build an AI research assistant that searches uploaded documents
and summarizes important research findings.
"""

try:
    print("GENERATING AGENT SPECIFICATION...\n")

    specification = generate_agent_spec(idea)

    print("CREATING BASE TOOL REGISTRY...\n")

    base_registry = create_default_registry()

    print("MAPPING AGENT TOOLS...\n")

    agent_registry, unavailable_tools = create_agent_registry(
        specification,
        base_registry
    )

    print("AGENT TOOLS")
    print("=" * 40)

    for tool in agent_registry.list_tools():
        print(tool["name"])

    print("\nUNAVAILABLE TOOLS")
    print("=" * 40)

    for tool in unavailable_tools:
        print(tool)

except Exception as error:
    print("\nTEST FAILED:")
    print(error)
