
from backend.app.groundability.answer_generator import (
    GroundedAnswerGenerator
)

generator = GroundedAnswerGenerator()

question = "How does machine learning help doctors?"

try:
    result = generator.answer(question)

    print("\nFORGEAI ANSWER")
    print("=" * 50)

    print(result["answer"])

    print("\nSOURCES:")
    for source in result["sources"]:
        print("-", source)

    print("\nGrounded:", result["grounded"])

except Exception as error:
    print("ANSWER GENERATION FAILED:", error)

