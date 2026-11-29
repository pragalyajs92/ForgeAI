
from backend.app.generator.llm import generate_response

try:
    print("Testing Groq connection...")

    result = generate_response(
        "Reply with: ForgeAI connection successful!"
    )

    print("\nSUCCESS!")
    print("Groq response:", result)

except Exception as error:
    print("\nCONNECTION FAILED!")
    print("Error:", error)
