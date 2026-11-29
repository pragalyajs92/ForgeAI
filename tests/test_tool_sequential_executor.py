
from backend.app.tools.default_tools import create_default_registry
from backend.app.tools.tool_planner import ToolPlanner
from backend.app.tools.tool_sequential_executor import ToolSequentialExecutor


registry = create_default_registry()

planner = ToolPlanner(registry)

executor = ToolSequentialExecutor(registry)

task = """
Search uploaded documents for information about
how machine learning helps doctors detect diseases.
Then summarize the important findings.
"""


try:
    print("STEP 1: GENERATING EXECUTION PLAN...\n")

    plan = planner.create_plan(task)

    for step in plan:
        print(
            f"Step {step['step']}: {step['tool']}"
        )

    print("\nSTEP 2: EXECUTING PLAN...\n")

    result = executor.execute_plan(task, plan)

    print("EXECUTION HISTORY")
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
    print("\nEXECUTION FAILED:")
    print(error)
