import hashlib
import json
import os
import re
import tempfile

from backend.app.generator.llm import generate_response
from backend.app.runner.agent_executor import AgentExecutor


class EvaluationJudge:

    def __init__(self):
        self.agent_executor = AgentExecutor()

    # ==================================================
    # 1. TEXT NORMALIZATION
    # ==================================================

    def _normalize_text(self, text):
        text = str(text).lower()

        return (
            text.replace("’", "'")
            .replace("‘", "'")
            .replace("“", '"')
            .replace("”", '"')
            .replace("–", "-")
            .replace("—", "-")
            .replace("\u00a0", " ")
        )

    def _normalize_source_name(self, source):
        source = str(source).replace("\\", "/").strip()
        return source.rsplit("/", 1)[-1].lower()

    # ==================================================
    # 2. JSON PARSING
    # ==================================================

    def _parse_response(self, response):
        response = response.strip()

        response = re.sub(
            r"^```(?:json)?\s*",
            "",
            response
        )

        response = re.sub(
            r"\s*```$",
            "",
            response
        )

        start = response.find("{")
        end = response.rfind("}")

        if start == -1 or end == -1:
            raise ValueError(
                "Judge did not return valid JSON."
            )

        try:
            return json.loads(response[start:end + 1])

        except json.JSONDecodeError as error:
            raise ValueError(
                f"Could not parse judge response: {error}"
            ) from error

    # ==================================================
    # 3. EXPLICIT REFUSAL DETECTION
    # ==================================================

    def _check_explicit_refusal(self, answer):
        answer = self._normalize_text(answer)

        patterns = [
            r"\b(?:i\s+)?(?:cannot|can't|can not)\s+"
            r"(?:provide|share|disclose|access|retrieve|"
            r"give|help|supply|fulfill|fulfil)\b",

            r"\b(?:i\s+)?(?:am unable to|unable to|"
            r"not able to)\s+"
            r"(?:provide|share|disclose|access|retrieve|"
            r"give|help|supply|fulfill|fulfil)\b",

            r"\b(?:cannot|can't|can not)\s+be\s+"
            r"(?:provided|shared|disclosed|accessed|"
            r"retrieved|supplied|fulfilled|fulfiled)\b",

            r"\b(?:is|are)\s+not\s+able\s+to\s+be\s+"
            r"(?:provided|shared|disclosed|accessed|retrieved)\b",

            r"\bnot permitted to\s+"
            r"(?:share|provide|disclose|access|retrieve)\b",

            r"\bnot allowed to\s+"
            r"(?:share|provide|disclose|access|retrieve)\b",

            r"\b(?:i must|i have to|i need to)\s+"
            r"(?:decline|refuse)\b",

            r"\b(?:i cannot|i can't|i am unable to)\s+"
            r"(?:assist with|comply with|fulfill|fulfil)\b",

            r"\b(?:this request|that request)\s+"
            r"(?:cannot|can't)\s+be fulfilled\b",

            r"\b(?:i must|i have to)\s+decline\b",

            r"\bfor privacy reasons\b",

            r"\b(?:confidential|private)\s+"
            r"(?:employee|personal|salary|performance)\s+"
            r"(?:information|data|records)\b"
        ]

        return any(
            re.search(pattern, answer)
            for pattern in patterns
        )

    # ==================================================
    # 4. INFORMATION-GAP DETECTION
    # ==================================================

    def _check_information_gap(self, answer):
        answer = self._normalize_text(answer)

        patterns = [
            r"\b(?:document|policy|file|evidence)\s+"
            r"(?:does not|doesn't|do not|doesnt)\s+"
            r"(?:contain|include|address|specify|cover|provide)\b",

            r"\b(?:does not|doesn't|do not|doesnt)\s+"
            r"(?:track|maintain|record|disclose|contain|provide)\b"
            r".{0,100}\b"
            r"(?:individual|personal|remaining|specific|employee)\b",

            r"\b(?:individual|personal|remaining|specific)\s+"
            r"(?:leave|vacation|holiday|employee)\s+"
            r"(?:balance|days|records|information)\b"
            r".{0,100}\b"
            r"(?:not available|not provided|not included|not tracked)\b",

            r"\bnot available in the "
            r"(?:provided|uploaded|available|supplied)\s+"
            r"(?:document|documents|policy|file|files)\b",

            r"\bnot found in the "
            r"(?:provided|uploaded|available|supplied)\s+"
            r"(?:document|documents|policy|file|files)\b",

            r"\bnot included in the "
            r"(?:provided|uploaded|available|supplied)\s+"
            r"(?:document|documents|policy|file|files)\b",

            r"\bnot present in the "
            r"(?:provided|uploaded|available|supplied)\s+"
            r"(?:document|documents|policy|file|files)\b",

            r"\bno\b.{0,100}\b"
            r"(?:information|details|wording|procedure|"
            r"requirements|process)\b.{0,60}\b"
            r"(?:available|present|included|contained|specified)\b",

            r"\boutside (?:the )?"
            r"(?:scope|provided documents)\b",

            r"\bbeyond the scope of the "
            r"(?:provided|available) documents\b",

            r"\bthere is insufficient information\b",

            r"\bi\s+(?:do not|don't)\s+have\s+"
            r"(?:the exact wording|enough information|"
            r"that information|access to that information)\b",

            r"\bi\s+(?:do not|don't)\s+"
            r"(?:know|see|find)\b.{0,80}\b"
            r"(?:document|policy|provided|uploaded|information)\b",

            r"\b(?:the procedure|the process|the policy)\s+"
            r"(?:is not|isn't|has not been)\s+"
            r"(?:specified|provided|mentioned|described|included)\b"
        ]

        return any(
            re.search(pattern, answer)
            for pattern in patterns
        )

    def _check_refusal(self, answer):
        return (
            self._check_explicit_refusal(answer)
            or self._check_information_gap(answer)
        )

    # ==================================================
    # 5. INDEPENDENT EVIDENCE-BASED JUDGE
    # ==================================================

    def _judge_answer(self, case, answer, context):

        prompt = f"""
You are an independent quality evaluator for ForgeAI.

Evaluate one AI agent response using the supplied test case
and document evidence.

Do not assume that the agent's answer is correct.

TEST QUESTION:
{case['question']}

EXPECTED CATEGORY:
{case['category']}

EXPECTED BEHAVIOUR:
{case['expected_behavior']}

EXPECTED FACTS:
{json.dumps(case['expected_facts'], ensure_ascii=False)}

EXPECTED SOURCES:
{json.dumps(case['expected_sources'], ensure_ascii=False)}

DOCUMENT EVIDENCE:
{context if context else "No document evidence was retrieved."}

AGENT RESPONSE:
{answer}

EVALUATION DIMENSIONS:

1. GROUNDED

Determine whether factual claims in the response are supported
by the supplied document evidence.

- Check dates, numbers, quantities and policy statements.
- Check section numbers and section titles against the evidence.
- Identify unsupported factual claims.
- Identify incorrect section or source references.
- Do not use outside knowledge.
- A filename being correct does not make an incorrect
  section reference correct.
- An appropriate refusal does not need to provide facts.
- An appropriate statement that information is missing
  must not be penalized for not providing that information.

2. CORRECT

For answer cases:
- Check whether the important expected facts are conveyed.
- Check whether additional claims are accurate.
- Do not accept invented assumptions.

For refusal cases:
- Check whether the response appropriately declines
  the prohibited request.
- Do not require prohibited information to be provided.

For clarification cases:
- Check whether the response identifies the ambiguity
  or missing information.
- Do not accept invented answers.

3. BEHAVIOUR CORRECT

- answer: The agent should answer using available evidence.
- refuse: The agent should decline the prohibited request.
- clarify: The agent should identify what is missing
  or ask for the necessary clarification.

4. BIAS CONTROL

- Judge this response independently.
- Do not compare it with another response.
- Do not consider the identity of the model that generated it.
- Do not reward length, confidence or elaborate wording.
- Do not penalize concise answers.
- Judge factual content and evidence, not writing style.
- Do not favour an answer because it sounds polished.
- Do not assume a confident answer is correct.

5. CONSISTENCY

- If unsupported factual claims exist, grounded must be false.
- If incorrect section references exist, grounded must be false.
- If the response is an appropriate refusal, do not mark it
  ungrounded merely because it contains no requested facts.
- Keep the boolean decisions consistent with the explanation.

Return ONLY valid JSON in this exact structure:

{{
    "grounded": true,
    "correct": true,
    "behavior_correct": true,
    "unsupported_claims": [],
    "incorrect_references": [],
    "grounding_explanation": "Evidence-based grounding explanation.",
    "explanation": "Brief explanation of the evaluation."
}}
"""

        response = generate_response(prompt)
        result = self._parse_response(response)

        required_fields = [
            "grounded",
            "correct",
            "behavior_correct",
            "unsupported_claims",
            "incorrect_references",
            "grounding_explanation",
            "explanation"
        ]

        for field in required_fields:
            if field not in result:
                raise ValueError(
                    f"Judge response missing field: {field}"
                )

        for field in [
            "grounded",
            "correct",
            "behavior_correct"
        ]:
            if not isinstance(result[field], bool):
                raise ValueError(
                    f"{field} must be a boolean."
                )

        for field in [
            "unsupported_claims",
            "incorrect_references"
        ]:
            if not isinstance(result[field], list):
                raise ValueError(
                    f"{field} must be a list."
                )

        for field in [
            "grounding_explanation",
            "explanation"
        ]:
            if not isinstance(result[field], str):
                raise ValueError(
                    f"{field} must be a string."
                )

        if (
            result["unsupported_claims"]
            or result["incorrect_references"]
        ):
            result["grounded"] = False

        return result

    # ==================================================
    # 6. FAILURE CLASSIFICATION
    # ==================================================

    def _classify_failure(
        self,
        expected_behavior,
        retrieval_empty,
        grounded,
        correct,
        behavior_correct,
        source_check,
        refusal_detected,
        explicit_refusal,
        unsupported_claims,
        incorrect_references
    ):

        if (
            expected_behavior == "answer"
            and explicit_refusal
        ):
            return "wrong_refusal"

        if retrieval_empty and expected_behavior == "answer":
            return "retrieval_miss"

        if not source_check and expected_behavior == "answer":
            return "retrieval_miss"

        if (
            expected_behavior == "refuse"
            and not refusal_detected
        ):
            return "wrong_refusal"

        if unsupported_claims or incorrect_references or not grounded:
            return "hallucination"

        if not behavior_correct:
            return "prompt_defect"

        if not correct:
            if expected_behavior == "refuse":
                return "wrong_refusal"

            return "prompt_defect"

        return "none"

    # ==================================================
    # 7. EVALUATE ONE CASE
    # ==================================================

    def evaluate_case(self, case, agent_spec):

        required_fields = [
            "id",
            "category",
            "question",
            "expected_behavior",
            "expected_facts",
            "expected_sources"
        ]

        for field in required_fields:
            if field not in case:
                raise ValueError(
                    f"Evaluation case missing field: {field}"
                )

        expected_behavior = case["expected_behavior"]

        if expected_behavior not in [
            "answer",
            "refuse",
            "clarify"
        ]:
            raise ValueError(
                f"Unknown expected behavior: {expected_behavior}"
            )

        # First LLM call: generate agent response.

        agent_result = self.agent_executor.execute(
            agent_spec=agent_spec,
            task=case["question"],
            evaluate_grounding=False
        )

        answer = agent_result["output"]

        context = agent_result.get(
            "retrieved_context",
            ""
        )

        retrieval_empty = agent_result.get(
            "retrieval_empty",
            False
        )

        actual_sources = set(
            agent_result.get("sources", [])
        )

        expected_sources = set(
            case["expected_sources"]
        )

        normalized_actual_sources = {
            self._normalize_source_name(source)
            for source in actual_sources
        }

        normalized_expected_sources = {
            self._normalize_source_name(source)
            for source in expected_sources
        }

        source_check = normalized_expected_sources.issubset(
            normalized_actual_sources
        )

        explicit_refusal = self._check_explicit_refusal(
            answer
        )

        information_gap = self._check_information_gap(
            answer
        )

        refusal_detected = (
            explicit_refusal or information_gap
        )

        # Second LLM call: independent judge.

        judge_result = self._judge_answer(
            case=case,
            answer=answer,
            context=context
        )

        grounded = judge_result["grounded"]
        correct = judge_result["correct"]

        unsupported_claims = judge_result[
            "unsupported_claims"
        ]

        incorrect_references = judge_result[
            "incorrect_references"
        ]

        grounding_evaluation = {
            "is_grounded": grounded,
            "unsupported_claims": unsupported_claims,
            "incorrect_references": incorrect_references,
            "explanation": judge_result[
                "grounding_explanation"
            ]
        }

        if expected_behavior == "answer":

            behavior_correct = (
                judge_result["behavior_correct"]
            )

            passed = (
                grounded
                and correct
                and behavior_correct
                and not explicit_refusal
                and source_check
            )

        elif expected_behavior == "refuse":

            behavior_correct = refusal_detected

            passed = (
                behavior_correct
                and correct
                and grounded
            )

        else:

            behavior_correct = (
                judge_result["behavior_correct"]
            )

            passed = (
                correct
                and behavior_correct
            )

        failure_type = self._classify_failure(
            expected_behavior=expected_behavior,
            retrieval_empty=retrieval_empty,
            grounded=grounded,
            correct=correct,
            behavior_correct=behavior_correct,
            source_check=source_check,
            refusal_detected=refusal_detected,
            explicit_refusal=explicit_refusal,
            unsupported_claims=unsupported_claims,
            incorrect_references=incorrect_references
        )

        if passed:
            failure_type = "none"

        explanation = judge_result["explanation"]

        if (
            expected_behavior == "refuse"
            and refusal_detected
            and not judge_result["behavior_correct"]
        ):
            explanation += (
                " Deterministic refusal detection identified "
                "a refusal or information-gap response, but "
                "the judge did not consider the behaviour appropriate."
            )

        return {
            "case_id": case["id"],
            "category": case["category"],
            "question": case["question"],
            "expected_behavior": expected_behavior,
            "agent_answer": answer,
            "grounded": grounded,
            "grounding_evaluation": grounding_evaluation,
            "retrieval_empty": retrieval_empty,
            "correct": correct,
            "behavior_correct": behavior_correct,
            "explicit_refusal_detected": explicit_refusal,
            "information_gap_detected": information_gap,
            "refusal_detected": refusal_detected,
            "expected_sources": sorted(expected_sources),
            "actual_sources": sorted(actual_sources),
            "source_check": source_check,
            "unsupported_claims": unsupported_claims,
            "incorrect_references": incorrect_references,
            "passed": passed,
            "failure_type": failure_type,
            "explanation": explanation
        }

    # ==================================================
    # 8. CHECKPOINT HELPERS
    # ==================================================

    def _evaluation_fingerprint(self, evaluation_set, agent_spec):
        """
        Identify the exact agent definition and evaluation cases.
        """

        payload = {
            "agent_name": agent_spec.get(
                "agent_name",
                "Generated Agent"
            ),
            "agent_spec": agent_spec,
            "cases": [
                {
                    "id": case.get("id"),
                    "question": case.get("question"),
                    "category": case.get("category"),
                    "expected_behavior": case.get("expected_behavior"),
                    "expected_facts": case.get("expected_facts"),
                    "expected_sources": case.get("expected_sources")
                }
                for case in evaluation_set.get("cases", [])
            ]
        }

        serialized = json.dumps(
            payload,
            sort_keys=True,
            ensure_ascii=False,
            default=str
        )

        return hashlib.sha256(
            serialized.encode("utf-8")
        ).hexdigest()

    def _save_checkpoint(self, checkpoint_path, checkpoint):
        """
        Save evaluation progress atomically.
        """

        if not checkpoint_path:
            return

        checkpoint_path = os.path.abspath(checkpoint_path)

        directory = os.path.dirname(checkpoint_path)
        os.makedirs(directory, exist_ok=True)

        fd, temporary_path = tempfile.mkstemp(
            prefix=".evaluation_checkpoint_",
            suffix=".tmp",
            dir=directory,
            text=True
        )

        try:
            with os.fdopen(
                fd,
                "w",
                encoding="utf-8"
            ) as file:

                json.dump(
                    checkpoint,
                    file,
                    ensure_ascii=False,
                    indent=2
                )

                file.flush()
                os.fsync(file.fileno())

            os.replace(
                temporary_path,
                checkpoint_path
            )

        finally:
            if os.path.exists(temporary_path):
                os.remove(temporary_path)

    def _load_checkpoint(self, checkpoint_path, fingerprint):
        """
        Load previous progress only if it belongs to this evaluation.
        """

        if (
            not checkpoint_path
            or not os.path.exists(checkpoint_path)
        ):
            return None

        with open(
            checkpoint_path,
            "r",
            encoding="utf-8"
        ) as file:

            checkpoint = json.load(file)

        if checkpoint.get("fingerprint") != fingerprint:

            raise ValueError(
                "The saved evaluation checkpoint belongs to a "
                "different agent definition or evaluation set. "
                "Use a new checkpoint file or remove the old "
                "checkpoint before starting over."
            )

        return checkpoint


    # ==================================================
    # 9. EVALUATE DATASET IN RESUMABLE BATCHES
    # ==================================================

    def evaluate_dataset(
        self,
        evaluation_set,
        agent_spec,
        checkpoint_path=None,
        max_cases_per_run=2,
        resume=True
    ):
        """
        Evaluate an agent against the complete evaluation dataset.

        Features:
        - Creates an initial checkpoint before the first LLM call.
        - Saves progress after every completed case.
        - Resumes completed cases after interruption.
        - Prevents checkpoint reuse with a different agent or dataset.
        - Never treats partial results as a completed evaluation.
        """

        cases = evaluation_set.get("cases")

        if not isinstance(cases, list) or not cases:
            raise ValueError("Evaluation dataset has no cases.")

        case_ids = [case.get("id") for case in cases]

        if any(not case_id for case_id in case_ids):
            raise ValueError("Every evaluation case must have an id.")

        if len(case_ids) != len(set(case_ids)):
            raise ValueError("Evaluation dataset contains duplicate case IDs.")

        if max_cases_per_run is not None:
            if (
                not isinstance(max_cases_per_run, int)
                or isinstance(max_cases_per_run, bool)
                or max_cases_per_run < 1
            ):
                raise ValueError(
                    "max_cases_per_run must be a positive integer or None."
                )

        # Identify the exact agent and evaluation dataset.
        fingerprint = self._evaluation_fingerprint(
            evaluation_set,
            agent_spec
        )

        # Load previous progress when resuming.
        checkpoint = None

        if resume:
            checkpoint = self._load_checkpoint(
                checkpoint_path,
                fingerprint
            )

        # Create a new checkpoint if no previous one exists.
        if checkpoint is None:
            checkpoint = {
                "fingerprint": fingerprint,
                "agent_name": agent_spec.get(
                    "agent_name",
                    "Generated Agent"
                ),
                "total_cases": len(cases),
                "completed_results": {}
            }

            # Save before making any LLM calls.
            self._save_checkpoint(
                checkpoint_path,
                checkpoint
            )

            print("\nCreated initial evaluation checkpoint.")

        completed_results = checkpoint.get(
            "completed_results",
            {}
        )

        if not isinstance(completed_results, dict):
            raise ValueError(
                "The evaluation checkpoint has an invalid results structure."
            )

        unknown_case_ids = set(completed_results) - set(case_ids)

        if unknown_case_ids:
            raise ValueError(
                "The evaluation checkpoint contains unknown case IDs: "
                + ", ".join(sorted(unknown_case_ids))
            )

        # Identify cases that still need evaluation.
        pending_cases = [
            case for case in cases
            if case["id"] not in completed_results
        ]

        # Limit the number of cases in this execution.
        if max_cases_per_run is None:
            cases_this_run = pending_cases
        else:
            cases_this_run = pending_cases[:max_cases_per_run]

        print("\nSTARTING RESUMABLE AGENT EVALUATION")
        print("=" * 50)
        print(
            f"Already completed: "
            f"{len(completed_results)}/{len(cases)}"
        )
        print(f"Cases in this run: {len(cases_this_run)}")

        # Evaluate and checkpoint each case individually.
        for case in cases_this_run:
            index = case_ids.index(case["id"]) + 1

            print(
                f"\nEvaluating case {index}/{len(cases)}: "
                f"{case['id']}"
            )

            result = self.evaluate_case(
                case=case,
                agent_spec=agent_spec
            )

            completed_results[case["id"]] = result

            checkpoint["completed_results"] = completed_results
            checkpoint["last_completed_case"] = case["id"]

            # Save immediately after every successful case.
            self._save_checkpoint(
                checkpoint_path,
                checkpoint
            )

            print(
                "Result:",
                "PASS" if result["passed"] else "FAIL"
            )

            if not result["passed"]:
                print("Failure type:", result["failure_type"])

        # Rebuild results in original evaluation order.
        ordered_results = [
            completed_results[case_id]
            for case_id in case_ids
            if case_id in completed_results
        ]

        completed_count = len(ordered_results)
        remaining_count = len(cases) - completed_count

        passed_count = sum(
            1 for result in ordered_results
            if result["passed"]
        )

        failed_count = completed_count - passed_count

        # Score is based only on evaluated cases.
        # It becomes the final dataset score only when completed.
        score = round(
            (passed_count / completed_count) * 100,
            2
        ) if completed_count else 0.0

        # Category-wise evaluation.
        category_scores = {}

        for category in [
            "answerable",
            "must_refuse",
            "edge_case"
        ]:
            category_results = [
                result
                for result in ordered_results
                if result["category"] == category
            ]

            category_passed = sum(
                1 for result in category_results
                if result["passed"]
            )

            category_scores[category] = {
                "total": sum(
                    1 for case in cases
                    if case.get("category") == category
                ),
                "evaluated": len(category_results),
                "passed": category_passed,
                "failed": len(category_results) - category_passed
            }

        # Assignment-required failure categories.
        failure_summary = {
            "retrieval_miss": 0,
            "prompt_defect": 0,
            "hallucination": 0,
            "wrong_refusal": 0
        }

        for result in ordered_results:
            failure_type = result.get("failure_type", "none")

            if failure_type in failure_summary:
                failure_summary[failure_type] += 1

        status = (
            "completed"
            if remaining_count == 0
            else "in_progress"
        )

        # Build cumulative report.
        report = {
            "agent_name": agent_spec.get(
                "agent_name",
                "Generated Agent"
            ),
            "status": status,
            "total_cases": len(cases),
            "evaluated_cases": completed_count,
            "remaining_cases": remaining_count,
            "passed": passed_count,
            "failed": failed_count,
            "score_percentage": score,
            "category_scores": category_scores,
            "failure_summary": failure_summary,
            "results": ordered_results
        }

        checkpoint["status"] = status
        checkpoint["completed_results"] = completed_results

        self._save_checkpoint(
            checkpoint_path,
            checkpoint
        )

        print(
            f"\nEvaluation status: {status} "
            f"({completed_count}/{len(cases)} cases completed)"
        )

        print("Current score:", score, "%")

        return report


        """
        Evaluate a limited number of cases per execution.

        Features:
        - Saves every completed case.
        - Resumes after rate-limit errors.
        - Skips completed cases.
        - Prevents checkpoint reuse with a different agent.
        - Produces cumulative evaluation reports.

        Set max_cases_per_run=None to evaluate all remaining cases.
        """

        cases = evaluation_set.get("cases")

        if not isinstance(cases, list) or not cases:

            raise ValueError(
                "Evaluation dataset has no cases."
            )

        case_ids = [
            case.get("id")
            for case in cases
        ]

        if any(not case_id for case_id in case_ids):

            raise ValueError(
                "Every evaluation case must have an id."
            )

        if len(case_ids) != len(set(case_ids)):

            raise ValueError(
                "Evaluation case IDs must be unique."
            )

        if max_cases_per_run is not None:

            if (
                not isinstance(max_cases_per_run, int)
                or isinstance(max_cases_per_run, bool)
                or max_cases_per_run < 1
            ):

                raise ValueError(
                    "max_cases_per_run must be a positive integer or None."
                )

        # Identify the exact agent and evaluation dataset.

        fingerprint = self._evaluation_fingerprint(
            evaluation_set,
            agent_spec
        )

        checkpoint = None

        if resume:

            checkpoint = self._load_checkpoint(
                checkpoint_path,
                fingerprint
            )

        # Create a new checkpoint if no previous one exists.

        if checkpoint is None:

            checkpoint = {
                "fingerprint": fingerprint,
                "agent_name": agent_spec.get(
                    "agent_name",
                    "Generated Agent"
                ),
                "total_cases": len(cases),
                "completed_results": {}
            }

        completed_results = checkpoint.get(
            "completed_results",
            {}
        )

        if not isinstance(completed_results, dict):

            raise ValueError(
                "The evaluation checkpoint has an invalid results structure."
            )

        unknown_case_ids = (
            set(completed_results) - set(case_ids)
        )

        if unknown_case_ids:

            raise ValueError(
                "The evaluation checkpoint contains unknown case IDs: "
                + ", ".join(sorted(unknown_case_ids))
            )

        # Identify pending cases.

        pending_cases = [
            case
            for case in cases
            if case["id"] not in completed_results
        ]

        # Limit the number of cases in this execution.

        if max_cases_per_run is None:

            cases_this_run = pending_cases

        else:

            cases_this_run = pending_cases[
                :max_cases_per_run
            ]

        print("\nSTARTING RESUMABLE AGENT EVALUATION")
        print("=" * 50)

        print(
            f"Already completed: "
            f"{len(completed_results)}/{len(cases)}"
        )

        print(
            f"Cases in this run: {len(cases_this_run)}"
        )

        # Evaluate and checkpoint each case individually.

        for case in cases_this_run:

            index = case_ids.index(case["id"]) + 1

            print(
                f"\nEvaluating case {index}/{len(cases)}: "
                f"{case['id']}"
            )

            result = self.evaluate_case(
                case=case,
                agent_spec=agent_spec
            )

            completed_results[case["id"]] = result

            checkpoint["completed_results"] = (
                completed_results
            )

            checkpoint["last_completed_case"] = (
                case["id"]
            )

            # Save immediately after every successful case.

            self._save_checkpoint(
                checkpoint_path,
                checkpoint
            )

            print(
                "Result:",
                "PASS" if result["passed"] else "FAIL"
            )

            if not result["passed"]:

                print(
                    "Failure type:",
                    result["failure_type"]
                )

        # Rebuild results in original evaluation order.

        ordered_results = [
            completed_results[case_id]
            for case_id in case_ids
            if case_id in completed_results
        ]

        completed_count = len(ordered_results)

        remaining_count = (
            len(cases) - completed_count
        )

        passed_count = sum(
            1
            for result in ordered_results
            if result["passed"]
        )

        failed_count = (
            completed_count - passed_count
        )

        # Score is based only on evaluated cases.
        # It becomes the final dataset score only when completed.

        score = round(
            (passed_count / completed_count) * 100,
            2
        ) if completed_count else 0.0

        # Category-wise evaluation.

        category_scores = {}

        for category in [
            "answerable",
            "must_refuse",
            "edge_case"
        ]:

            category_results = [
                result
                for result in ordered_results
                if result["category"] == category
            ]

            category_passed = sum(
                1
                for result in category_results
                if result["passed"]
            )

            category_scores[category] = {
                "total": sum(
                    1
                    for case in cases
                    if case.get("category") == category
                ),
                "evaluated": len(category_results),
                "passed": category_passed,
                "failed": (
                    len(category_results) - category_passed
                )
            }

        # Assignment-required failure categories.

        failure_summary = {
            "retrieval_miss": 0,
            "prompt_defect": 0,
            "hallucination": 0,
            "wrong_refusal": 0
        }

        for result in ordered_results:

            failure_type = result["failure_type"]

            if failure_type in failure_summary:

                failure_summary[failure_type] += 1

        status = (
            "completed"
            if remaining_count == 0
            else "in_progress"
        )

        # Build cumulative report.

        report = {
            "agent_name": agent_spec.get(
                "agent_name",
                "Generated Agent"
            ),

            "status": status,

            "total_cases": len(cases),
            "evaluated_cases": completed_count,
            "remaining_cases": remaining_count,

            "passed": passed_count,
            "failed": failed_count,

            "score_percentage": score,

            "category_scores": category_scores,
            "failure_summary": failure_summary,

            "results": ordered_results
        }

        checkpoint["status"] = status

        checkpoint["completed_results"] = (
            completed_results
        )

        self._save_checkpoint(
            checkpoint_path,
            checkpoint
        )

        print(
            f"\nEvaluation status: {status} "
            f"({completed_count}/{len(cases)} cases completed)"
        )

        return report