
from backend.app.tools.tool_registry import ToolRegistry
from backend.app.tools.tool_planner import ToolPlanner
from backend.app.tools.tool_sequential_executor import ToolSequentialExecutor


class ToolAgent:

    def __init__(self, registry: ToolRegistry):
        self.registry = registry

        self.planner = ToolPlanner(registry)

        self.executor = ToolSequentialExecutor(registry)

    def run(self, task: str) -> dict:

        if not task or not task.strip():
            raise ValueError("Task cannot be empty.")

        # Step 1: Create an execution plan
        plan = self.planner.create_plan(task)

        if not plan:
            return {
                "status": "no_tool_available",
                "plan": [],
                "execution_history": [],
                "final_result": None
            }

        # Step 2: Execute the complete plan
        execution = self.executor.execute_plan(
            task=task,
            plan=plan
        )

        # Step 3: Return the complete execution details
        return {
            "status": execution["status"],
            "plan": plan,
            "execution_history": execution["execution_history"],
            "final_result": execution["final_result"]
        }
