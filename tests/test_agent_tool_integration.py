
from backend.app.generator.spec_generator import generate_agent_spec
from backend.app.tools.default_tools import create_default_registry
from backend.app.tools.tool_mapper import create_agent_registry
from backend.app.tools.tool_agent import ToolAgent


idea = """
Build an AI research assistant that searches uploaded documents
and summarizes important research findings.
"""

task = """
Search the uploaded documents for information about
how machine learning helps doctors detect diseases.
"""


try:
    print("STEP 1: GENERATING AGENT SPECIFICATION...\n")

    specification = generate_agent_spec(idea)

    print("Generated:", specification["agent_name"])

    print("\nSTEP 2: CREATING BASE TOOL REGISTRY...\n")

    base_registry = create_default_registry()

    print("\nSTEP 3: MAPPING AGENT TOOLS...\n")

    agent_registry, unavailable_tools = create_agent_registry(
        specification,
        base_registry
    )

    print("Available agent tools:")

    for tool in agent_registry.list_tools():
        print("-", tool["name"])

    print("\nUnavailable tools:")

    for tool in unavailable_tools:
        print("-", tool)

    print("\nSTEP 4: RUNNING TOOL AGENT...\n")

    agent = ToolAgent(agent_registry)

    result = agent.run(task)

    print("FINAL RESULT")
    print("=" * 45)

    print("Status:", result["status"])
    print("Selected tool:", result["selection"]["selected_tool"])
    print("Execution:", result["execution"])

except Exception as error:
    print("\nINTEGRATION TEST FAILED:")
    print(error)
