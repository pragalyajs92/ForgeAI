
import json
import re

from backend.app.generator.llm import generate_response


class GroundabilityEvaluator:

    def _parse_response(self, response):

        response = response.strip()

        response = re.sub(r"^```(?:json)?\s*", "", response)
        response = re.sub(r"\s*```$", "", response)

        start = response.find("{")
        end = response.rfind("}")

        if start == -1 or end == -1:
            raise ValueError(
                "Groundability evaluator did not return valid JSON."
            )

        try:
            return json.loads(response[start:end + 1])
        except json.JSONDecodeError as error:
            raise ValueError(
                f"Invalid evaluator response: {error}"
            ) from error

    def evaluate(self, answer: str, context: str) -> dict:

        if not isinstance(answer, str) or not answer.strip():
            raise ValueError("Answer cannot be empty.")

        if not isinstance(context, str) or not context.strip():
            return {
                "is_grounded": False,
                "score": 0.0,
                "supported_claims": [],
                "unsupported_claims": [
                    "No supporting document context was retrieved."
                ],
                "explanation": "Grounding cannot be established without evidence."
            }

        prompt = f"""
You are ForgeAI's independent Groundability Evaluator.

Your task is to inspect every factual claim in an AI agent's
answer and determine whether the supplied document context
supports it.

DOCUMENT CONTEXT:
{context}

AGENT ANSWER:
{answer}

INSTRUCTIONS:

1. Break the answer into individual factual claims.

2. For each claim, check whether the document context
   directly supports it.

3. Check:
   - Numbers, dates, durations and quantities.
   - Names and other factual details.
   - Policy conditions and exceptions.
   - Claims about what a document does or does not contain.
   - Section numbers and source references.
   - Additional claims that go beyond the question.

4. A claim is supported only when the supplied context
   provides sufficient evidence.

5. Do not use outside knowledge or assumptions.

6. Do not assume a claim is true just because it sounds
   reasonable.

7. Do not penalize an answer for being concise.

8. If a response explicitly says information is unavailable,
   check whether the supplied context supports that limitation.

9. If even one material factual claim is unsupported,
   the overall answer must be marked not grounded.

10. A refusal that makes no unsupported factual claims can
    be grounded when its reason is supported by the context.

SCORING:
- 1.0: All factual claims are supported.
- Between 0.5 and 0.99: Some claims are supported, but at least
  one claim is incomplete or unsupported.
- Between 0.0 and 0.49: Most claims are unsupported or evidence
  is insufficient.
- 0.0: No usable evidence supports the answer.

Return ONLY valid JSON:

{{
    "is_grounded": true,
    "score": 1.0,
    "supported_claims": [],
    "unsupported_claims": [],
    "explanation": ""
}}
"""

        response = generate_response(prompt)
        result = self._parse_response(response)

        required_fields = [
            "is_grounded",
            "score",
            "supported_claims",
            "unsupported_claims",
            "explanation"
        ]

        for field in required_fields:
            if field not in result:
                raise ValueError(
                    f"Missing evaluator field: {field}"
                )

        if not isinstance(result["is_grounded"], bool):
            raise ValueError("is_grounded must be a boolean.")

        if (
            isinstance(result["score"], bool)
            or not isinstance(result["score"], (int, float))
        ):
            raise ValueError("Score must be numeric.")

        if not 0 <= result["score"] <= 1:
            raise ValueError("Score must be between 0 and 1.")

        if not isinstance(result["supported_claims"], list):
            raise ValueError("supported_claims must be a list.")

        if not isinstance(result["unsupported_claims"], list):
            raise ValueError("unsupported_claims must be a list.")

        if not isinstance(result["explanation"], str):
            raise ValueError("explanation must be a string.")

        # Enforce consistency between claims and grounding status.
        if result["unsupported_claims"]:
            result["is_grounded"] = False

        if result["score"] < 1.0 and result["unsupported_claims"]:
            result["is_grounded"] = False

        return result
