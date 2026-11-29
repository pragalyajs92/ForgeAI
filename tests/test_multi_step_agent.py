
from backend.app.tools.default_tools import create_default_registry
from backend.app.tools.tool_agent import ToolAgent


registry = create_default_registry()

agent = ToolAgent(registry)

task = """
Search the uploaded documents for information about
how machine learning helps doctors detect diseases.
Then summarize the important findings.
"""


try:
    print("FORGEAI MULTI-STEP AGENT STARTED...\n")

    result = agent.run(task)

    print("EXECUTION PLAN")
    print("=" * 45)

    for step in result["plan"]:
        print(
            f"Step {step['step']}: {step['tool']} "
            f"- {step['purpose']}"
        )

    print("\nEXECUTION HISTORY")
    print("=" * 45)

    for execution in result["execution_history"]:
        print("\nTool:", execution["tool"])
        print("Status:", execution["status"])

        if execution["status"] == "success":
            print("Result:", execution["result"])
        else:
            print("Error:", execution["error"])

    print("\nFINAL STATUS:", result["status"])

    print("\nFINAL RESULT:")
    print(result["final_result"])

except Exception as error:
    print("\nAGENT FAILED:")
    print(error)
