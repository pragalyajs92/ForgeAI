
from backend.app.groundability.answer_generator import (
    GroundedAnswerGenerator
)
from backend.app.groundability.evaluator import (
    GroundabilityEvaluator
)


class ForgeAIPipeline:

    def __init__(self):
        self.answer_generator = GroundedAnswerGenerator()
        self.evaluator = GroundabilityEvaluator()

    def run(self, question: str) -> dict:

        # Step 1: Generate answer using retrieved context
        result = self.answer_generator.answer(question)

        if not result["sources"]:
            return {
                **result,
                "evaluation": None
            }

        # Step 2: Retrieve the supporting context again
        retrieved = (
            self.answer_generator
            .retrieval_engine
            .retrieve(question, top_k=3)
        )

        context = "\n\n".join(
            item["content"] for item in retrieved
        )

        # Step 3: Evaluate answer against context
        evaluation = self.evaluator.evaluate(
            answer=result["answer"],
            context=context
        )

        # Step 4: Return complete result
        return {
            "answer": result["answer"],
            "sources": list(set(result["sources"])),
            "grounded": evaluation["is_grounded"],
            "evaluation": evaluation
        }
