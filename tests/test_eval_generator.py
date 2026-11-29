
import json
import os

from backend.app.intake.intake_interviewer import IntakeInterviewer
from backend.app.evaluation.eval_generator import EvalGenerator


def main():
    # Load the intake requirements
    with open("artifacts/intake_requirements.json", "r", encoding="utf-8") as file:
        requirements = json.load(file)

    # Load the generated agent specification
    with open("artifacts/agent_spec.json", "r", encoding="utf-8") as file:
        agent_spec = json.load(file)

    # Inspect the actual HR documents
    interviewer = IntakeInterviewer()
    documents = interviewer.inspect_documents("data/test_hr_docs")

    if not documents:
        raise ValueError("No documents found in data/test_hr_docs")

    print(f"Documents loaded: {len(documents)}")

    # Generate the evaluation cases
    generator = EvalGenerator()

    evaluation_set = generator.generate_eval_set(
        requirements=requirements,
        documents=documents,
        agent_spec=agent_spec
    )

    # Save the generated evaluation set
    os.makedirs("artifacts", exist_ok=True)

    output_path = "artifacts/evaluation_set.json"

    with open(output_path, "w", encoding="utf-8") as file:
        json.dump(evaluation_set, file, indent=4, ensure_ascii=False)

    print("\nEVALUATION SET GENERATED SUCCESSFULLY")
    print("-------------------------------------")
    print(f"Total cases: {evaluation_set['total_cases']}")

    print("\nCategory distribution:")
    for category, count in evaluation_set["category_counts"].items():
        print(f"{category}: {count}")

    print(f"\nSaved to: {output_path}")


if __name__ == "__main__":
    main()
