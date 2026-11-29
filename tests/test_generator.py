
import json
import os

from backend.app.intake.intake_interviewer import IntakeInterviewer
from backend.app.generator.spec_generator import generate_agent_spec


try:
    print("STEP 1: LOADING REQUIREMENTS...\n")

    with open(
        "artifacts/intake_requirements.json",
        "r",
        encoding="utf-8"
    ) as file:
        requirements = json.load(file)

    print("Agent:", requirements["agent_name"])

    print("\nSTEP 2: LOADING DOCUMENTS...\n")

    interviewer = IntakeInterviewer()
    documents = interviewer.inspect_documents("data/test_hr_docs")

    print("Documents found:", len(documents))

    print("\nSTEP 3: GENERATING AGENT...\n")

    specification = generate_agent_spec(
        requirements=requirements,
        documents=documents
    )

    os.makedirs("artifacts", exist_ok=True)

    with open(
        "artifacts/agent_spec.json",
        "w",
        encoding="utf-8"
    ) as file:
        json.dump(
            specification,
            file,
            indent=4,
            ensure_ascii=False
        )

    print("AGENT GENERATED SUCCESSFULLY!")
    print("Specification saved to: artifacts/agent_spec.json")
    print(json.dumps(specification, indent=4, ensure_ascii=False))

except Exception as error:
    print("\nGENERATION STOPPED:")
    print(error)
