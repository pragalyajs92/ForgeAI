
import json

from backend.app.groundability.evaluator import (
    GroundabilityEvaluator
)

evaluator = GroundabilityEvaluator()

context = """
Machine learning models can assist doctors
in detecting diseases from medical images.
"""

answer = """
Machine learning models help doctors detect
diseases using medical images. They can also
predict patient mortality with 99% accuracy.
"""

try:
    result = evaluator.evaluate(answer, context)

    print("\nGROUNDABILITY EVALUATION")
    print("=" * 45)
    print(json.dumps(result, indent=4))

except Exception as error:
    print("EVALUATION FAILED:", error)
