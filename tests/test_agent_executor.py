
import json

from backend.app.runner.agent_executor import AgentExecutor


try:
    print("STEP 1: LOADING GENERATED AGENT...\n")

    with open(
        "artifacts/agent_spec.json",
        "r",
        encoding="utf-8"
    ) as file:
        agent_spec = json.load(file)

    print("Agent:", agent_spec["agent_name"])

    print("\nSTEP 2: EXECUTING AGENT...\n")

    executor = AgentExecutor()

    task = "What is the international relocation allowance? State that the company provides ₹50,000, and explain the eligibility criteria."
    result = executor.execute(
        agent_spec=agent_spec,
        task=task
    )

    print("AGENT EXECUTION SUCCESSFUL!")
    print("\nAgent:", result["agent_name"])
    print("Status:", result["status"])
    print("Grounded:", result["grounded"])
    print("Grounding Status:", result["grounding_status"])

    if result["grounding_evaluation"]:
        print(
            "Grounding Score:",
            result["grounding_evaluation"]["score"]
        )

        print(
            "Supported Claims:",
            result["grounding_evaluation"]["supported_claims"]
        )

        print(
            "Unsupported Claims:",
            result["grounding_evaluation"]["unsupported_claims"]
        )

    print("\nAGENT OUTPUT:\n")
    print(result["output"])

    print("\nSOURCES:")
    for source in result["sources"]:
        print("-", source)

except Exception as error:
    print("\nAGENT EXECUTION FAILED:")
    print(error)
