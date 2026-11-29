
import json

from backend.app.intake.intake_interviewer import IntakeInterviewer


interviewer = IntakeInterviewer()

brief = """
Build an HR policy assistant for shore staff.
It should answer questions about leave policies,
working hours, employee benefits and HR procedures.
"""


try:
    print("STEP 1: INSPECTING DOCUMENTS...\n")

    documents = interviewer.inspect_documents("data")

    print("Documents found:", len(documents))

    for document in documents:
        print("-", document["filename"])

    print("\nSTEP 2: GENERATING CLARIFICATION QUESTIONS...\n")

    questions = interviewer.generate_questions(
        brief=brief,
        documents=documents
    )

    print("CLARIFICATION QUESTIONS")
    print("=" * 45)

    answers = []

    for index, question in enumerate(questions, start=1):
        print(f"\nQ{index}: {question}")

        answer = input("Your answer: ")

        answers.append({
            "question": question,
            "answer": answer
        })

    print("\nSTEP 3: BUILDING REQUIREMENTS...\n")

    requirements = interviewer.build_requirements(
        brief=brief,
        documents=documents,
        answers=answers
    )

    print("GENERATED REQUIREMENTS DOCUMENT")
    print("=" * 45)

    print(json.dumps(requirements, indent=4))

    with open(
        "artifacts/intake_requirements.json",
        "w",
        encoding="utf-8"
    ) as file:
        json.dump(requirements, file, indent=4, ensure_ascii=False)

    print("\nRequirements saved successfully.")

except Exception as error:
    print("\nINTAKE TEST FAILED:")
    print(error)

