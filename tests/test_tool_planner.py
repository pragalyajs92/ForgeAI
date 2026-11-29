
from backend.app.tools.default_tools import create_default_registry
from backend.app.tools.tool_planner import ToolPlanner


registry = create_default_registry()

planner = ToolPlanner(registry)

task = """
Search uploaded documents for information about
how machine learning helps doctors detect diseases.
Then summarize the important findings.
"""

try:
    print("FORGEAI TOOL PLANNER STARTED...\n")

    plan = planner.create_plan(task)

    print("GENERATED EXECUTION PLAN")
    print("=" * 45)

    for step in plan:
        print(f"\nStep: {step['step']}")
        print("Tool:", step["tool"])
        print("Purpose:", step["purpose"])
        print("Input:", step["input_source"])

except Exception as error:
    print("\nPLANNER FAILED:")
    print(error)
