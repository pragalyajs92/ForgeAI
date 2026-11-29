
import json

from backend.app.intake.intake_interviewer import IntakeInterviewer
from backend.app.groundability.groundability_guard import GroundabilityGuard


def main():

    print("STEP 1: LOADING GENERATED REQUIREMENTS...\n")

    with open(
        "artifacts/intake_requirements.json",
        "r",
        encoding="utf-8"
    ) as file:
        requirements = json.load(file)

    print("Agent:", requirements["agent_name"])

    print("\nSTEP 2: INSPECTING UPLOADED DOCUMENTS...\n")

    interviewer = IntakeInterviewer()
    documents = interviewer.inspect_documents("data")

    print("Documents found:", len(documents))

    for document in documents:
        print("-", document["filename"])

    print("\nSTEP 3: RUNNING GROUNDABILITY GUARD...\n")

    guard = GroundabilityGuard()
    result = guard.check(requirements, documents)

    print("GROUNDABILITY REPORT")
    print("=" * 50)
    print(json.dumps(result, indent=4, ensure_ascii=False))

    with open(
        "artifacts/groundability_report.json",
        "w",
        encoding="utf-8"
    ) as file:
        json.dump(result, file, indent=4, ensure_ascii=False)

    print("\nReport saved to artifacts/groundability_report.json")

    if result["approved"]:
        print("\nRESULT: Requirements approved for agent generation.")
    else:
        print("\nRESULT: Agent generation should be blocked.")

    print("\nGROUNDABILITY TEST COMPLETED.")


if __name__ == "__main__":
    main()
