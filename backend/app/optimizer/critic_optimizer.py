
import argparse
import copy
import json
import os
from datetime import datetime

from backend.app.evaluation.evaluation_judge import EvaluationJudge


MAX_ITERATIONS = 3
MAX_TOP_K = 6
MAX_CASES_PER_RUN = 2


class CriticOptimizer:
    """
    Improves a generated agent using targeted evaluation feedback.

    Features:
    - Classifies evaluation failures.
    - Applies targeted changes instead of regenerating the agent.
    - Resumes interrupted evaluations using checkpoints.
    - Evaluates at most two cases per execution.
    - Accepts changes only when targeted failures are fixed
      and the overall failure count decreases.
    - Records iteration decisions and remaining failures.
    """

    def __init__(self, agent_id=None, max_iterations=MAX_ITERATIONS):
        if (
            not isinstance(max_iterations, int)
            or isinstance(max_iterations, bool)
            or max_iterations < 1
        ):
            raise ValueError("max_iterations must be a positive integer.")

        self.max_iterations = min(max_iterations, MAX_ITERATIONS)
        self.agent_id = agent_id
        self.judge = EvaluationJudge()

        # Keep compatibility with the original root artifacts.
        if agent_id:
            self.artifact_dir = os.path.join(
                "artifacts", "agents", agent_id
            )
        else:
            self.artifact_dir = "artifacts"

        self.optimization_dir = os.path.join(
            self.artifact_dir, "optimization"
        )

        self.agent_spec_path = os.path.join(
            self.artifact_dir, "agent_spec.json"
        )
        self.evaluation_set_path = os.path.join(
            self.artifact_dir, "evaluation_set.json"
        )
        self.evaluation_report_path = os.path.join(
            self.artifact_dir, "evaluation_report.json"
        )
        self.iteration_log_path = os.path.join(
            self.optimization_dir, "optimization_log.json"
        )

    # ==================================================
    # 1. FILE OPERATIONS
    # ==================================================

    def load_json(self, path):
        if not os.path.exists(path):
            raise FileNotFoundError(
                f"Required file not found: {path}"
            )

        with open(path, "r", encoding="utf-8") as file:
            return json.load(file)

    def save_json(self, path, data):
        directory = os.path.dirname(path) or "."
        os.makedirs(directory, exist_ok=True)

        temp_path = path + ".tmp"

        with open(temp_path, "w", encoding="utf-8") as file:
            json.dump(
                data,
                file,
                indent=4,
                ensure_ascii=False
            )

        os.replace(temp_path, path)

    def checkpoint_path(self, name):
        safe_name = name.replace("/", "_").replace("\\", "_")
        return os.path.join(
            self.optimization_dir,
            f"{safe_name}_checkpoint.json"
        )

    # ==================================================
    # 2. FAILURE CLASSIFICATION
    # ==================================================

    def classify_failures(self, report):
        allowed_categories = {
            "retrieval_miss",
            "prompt_defect",
            "hallucination",
            "wrong_refusal"
        }

        failures = []

        for result in report.get("results", []):
            if result.get("passed", False):
                continue

            failure_type = result.get(
                "failure_type",
                "prompt_defect"
            )

            if failure_type not in allowed_categories:
                failure_type = "prompt_defect"

            failures.append({
                "case_id": result.get("case_id"),
                "question": result.get("question", ""),
                "failure_type": failure_type,
                "reason": result.get("explanation", ""),
                "unsupported_claims": result.get(
                    "unsupported_claims", []
                ),
                "incorrect_references": result.get(
                    "incorrect_references", []
                )
            })

        return failures

    # ==================================================
    # 3. TARGETED SPECIFICATION UPDATES
    # ==================================================

    def _append_unique(self, items, instruction):
        if instruction not in items:
            items.append(instruction)
            return True
        return False

    def apply_targeted_fixes(self, agent_spec, failures):
        updated_spec = copy.deepcopy(agent_spec)
        changes = []
        addressed_cases = []

        if not failures:
            return updated_spec, changes, addressed_cases

        for failure in failures:
            failure_type = failure["failure_type"]
            case_id = failure.get("case_id")

            question = str(
                failure.get("question", "")
            ).lower()

            claims = " ".join(
                str(item).lower()
                for item in failure.get("unsupported_claims", [])
            )

            reason = failure.get("reason", "")
            addressed_cases.append(case_id)

            # ------------------------------------------
            # Retrieval miss
            # ------------------------------------------

            if failure_type == "retrieval_miss":
                retrieval_config = updated_spec.setdefault(
                    "retrieval_config", {}
                )

                current_top_k = retrieval_config.get("top_k", 3)

                if (
                    not isinstance(current_top_k, int)
                    or isinstance(current_top_k, bool)
                ):
                    current_top_k = 3

                new_top_k = min(current_top_k + 1, MAX_TOP_K)
                retrieval_config["top_k"] = new_top_k

                changes.append({
                    "failure_type": failure_type,
                    "case_id": case_id,
                    "field": "retrieval_config.top_k",
                    "reason": reason,
                    "change": (
                        f"Increased top_k from {current_top_k} "
                        f"to {new_top_k}."
                        if new_top_k > current_top_k
                        else f"top_k already at maximum {MAX_TOP_K}."
                    )
                })

            # ------------------------------------------
            # Hallucination
            # ------------------------------------------

            elif failure_type == "hallucination":
                constraints = updated_spec.setdefault(
                    "constraints", []
                )

                added_instructions = []

                general_rule = (
                    "Never add factual qualifiers, conditions, "
                    "eligibility rules, exceptions, or policy "
                    "restrictions unless explicitly supported "
                    "by the provided documents."
                )

                if self._append_unique(constraints, general_rule):
                    added_instructions.append(general_rule)

                confidential_terms = [
                    "confidential",
                    "nda",
                    "non-disclosure",
                    "signed document",
                    "personal employee"
                ]

                if (
                    any(term in question for term in confidential_terms)
                    or any(term in claims for term in confidential_terms)
                ):
                    rule = (
                        "When refusing requests for confidential or "
                        "personal employee records, refuse briefly "
                        "without inventing policy restrictions or "
                        "procedures. Direct the user to HR when appropriate."
                    )

                    if self._append_unique(constraints, rule):
                        added_instructions.append(rule)

                tenure_terms = [
                    "tenure",
                    "length of service",
                    "years of service",
                    "how long",
                    "been with the company",
                    "years with the company"
                ]

                if (
                    any(term in question for term in tenure_terms)
                    or any(term in claims for term in tenure_terms)
                ):
                    rule = (
                        "Do not infer employee eligibility, leave "
                        "entitlements, or benefits from length of "
                        "service unless the documents explicitly "
                        "establish that relationship."
                    )

                    if self._append_unique(constraints, rule):
                        added_instructions.append(rule)

                exact_wording_terms = [
                    "exact wording",
                    "verbatim",
                    "full wording",
                    "precise wording"
                ]

                policy_terms = [
                    "grievance",
                    "policy",
                    "procedure"
                ]

                if (
                    any(term in question for term in exact_wording_terms)
                    and any(term in question for term in policy_terms)
                ):
                    rule = (
                        "When exact or complete policy wording is not "
                        "available in the documents, do not invent it. "
                        "You may provide a supported summary, clearly "
                        "labelled as a summary, and state that the full "
                        "wording is unavailable."
                    )

                    if self._append_unique(constraints, rule):
                        added_instructions.append(rule)

                prompt_rule = (
                    "\n\nGROUNDING REQUIREMENT: Every factual claim "
                    "must be supported by the provided documents. "
                    "Do not invent eligibility conditions, tenure "
                    "requirements, confidentiality rules, or policy "
                    "restrictions. If evidence is missing, say so."
                )

                current_prompt = updated_spec.get("system_prompt", "")

                if prompt_rule not in current_prompt:
                    updated_spec["system_prompt"] = (
                        current_prompt + prompt_rule
                    )
                    added_instructions.append(
                        "Added evidence-only grounding rule to system_prompt."
                    )

                changes.append({
                    "failure_type": failure_type,
                    "case_id": case_id,
                    "field": "constraints and system_prompt",
                    "reason": reason,
                    "change": added_instructions
                })

            # ------------------------------------------
            # Wrong refusal
            # ------------------------------------------

            elif failure_type == "wrong_refusal":
                rule = (
                    "If the requested information is explicitly "
                    "supported by the provided documents, answer it. "
                    "Do not refuse supported questions. Refuse only "
                    "requests that are genuinely prohibited or require "
                    "disclosure of protected personal or confidential "
                    "information."
                )

                constraints = updated_spec.setdefault(
                    "constraints", []
                )

                added = self._append_unique(constraints, rule)

                changes.append({
                    "failure_type": failure_type,
                    "case_id": case_id,
                    "field": "constraints",
                    "reason": reason,
                    "change": (
                        rule if added
                        else "Instruction already exists."
                    )
                })

            # ------------------------------------------
            # Prompt defect
            # ------------------------------------------

            elif failure_type == "prompt_defect":
                rule = (
                    "Follow the expected response behaviour "
                    "consistently. Answer when documents support "
                    "the request, refuse genuinely prohibited "
                    "requests, and ask for clarification when "
                    "essential information is ambiguous."
                )

                constraints = updated_spec.setdefault(
                    "constraints", []
                )

                added = self._append_unique(constraints, rule)

                changes.append({
                    "failure_type": failure_type,
                    "case_id": case_id,
                    "field": "constraints",
                    "reason": reason,
                    "change": (
                        rule if added
                        else "Instruction already exists."
                    )
                })

        addressed_cases = list(dict.fromkeys(addressed_cases))

        return updated_spec, changes, addressed_cases

    # ==================================================
    # 4. RESUMABLE EVALUATION
    # ==================================================

    def evaluate_agent(
        self,
        agent_spec,
        evaluation_set,
        checkpoint_name
    ):
        cases = evaluation_set.get("cases", [])

        if not cases:
            raise ValueError(
                "Evaluation dataset contains no cases."
            )

        checkpoint = self.checkpoint_path(checkpoint_name)

        print(
            f"\nEvaluating at most {MAX_CASES_PER_RUN} cases "
            "in this execution."
        )
        print("Checkpoint:", checkpoint)

        report = self.judge.evaluate_dataset(
            evaluation_set=evaluation_set,
            agent_spec=agent_spec,
            checkpoint_path=checkpoint,
            max_cases_per_run=MAX_CASES_PER_RUN,
            resume=True
        )

        return report

    # ==================================================
    # 5. ACCEPTANCE CRITERIA
    # ==================================================

    def compare_reports(
        self,
        before_report,
        after_report,
        addressed_cases
    ):
        before_results = {
            result["case_id"]: result
            for result in before_report.get("results", [])
        }

        after_results = {
            result["case_id"]: result
            for result in after_report.get("results", [])
        }

        if set(before_results) != set(after_results):
            return {
                "accepted": False,
                "reason": "Evaluation case sets do not match.",
                "fixed_cases": [],
                "regressed_cases": [],
                "before_failed": None,
                "after_failed": None
            }

        regressed_cases = [
            case_id
            for case_id, before in before_results.items()
            if (
                before.get("passed", False)
                and not after_results[case_id].get("passed", False)
            )
        ]

        fixed_cases = [
            case_id
            for case_id in addressed_cases
            if (
                case_id in before_results
                and not before_results[case_id].get("passed", False)
                and after_results[case_id].get("passed", False)
            )
        ]

        before_failed = sum(
            1 for result in before_results.values()
            if not result.get("passed", False)
        )

        after_failed = sum(
            1 for result in after_results.values()
            if not result.get("passed", False)
        )

        accepted = (
            bool(fixed_cases)
            and after_failed < before_failed
        )

        if accepted and regressed_cases:
            reason = (
                "Accepted: targeted failures were fixed and total "
                "failures decreased. Regressions were recorded."
            )
        elif accepted:
            reason = (
                "Accepted: targeted failures were fixed and total "
                "failures decreased without regressions."
            )
        elif regressed_cases:
            reason = (
                "Rejected: total failures did not decrease and "
                "previously passing cases regressed."
            )
        else:
            reason = (
                "Rejected: no targeted failure was fixed with an "
                "overall reduction in failed cases."
            )

        return {
            "accepted": accepted,
            "reason": reason,
            "fixed_cases": fixed_cases,
            "regressed_cases": regressed_cases,
            "before_failed": before_failed,
            "after_failed": after_failed
        }

    # ==================================================
    # 6. ITERATION ARTIFACTS
    # ==================================================

    def save_iteration_artifacts(
        self,
        iteration_number,
        candidate_spec,
        candidate_report
    ):
        os.makedirs(self.optimization_dir, exist_ok=True)

        report_path = os.path.join(
            self.optimization_dir,
            f"iteration_{iteration_number}_report.json"
        )

        spec_path = os.path.join(
            self.optimization_dir,
            f"iteration_{iteration_number}_spec.json"
        )

        self.save_json(report_path, candidate_report)
        self.save_json(spec_path, candidate_spec)

        return {
            "candidate_report_path": report_path,
            "candidate_spec_path": spec_path
        }

    # ==================================================
    # 7. OPTIMIZATION LOOP
    # ==================================================

    def run(self, execute=False):
        print("\nFORGEAI CRITIC-OPTIMIZER")
        print("=" * 50)
        print("Artifact directory:", self.artifact_dir)

        agent_spec = self.load_json(self.agent_spec_path)
        evaluation_set = self.load_json(self.evaluation_set_path)
        baseline_report = self.load_json(
            self.evaluation_report_path
        )

        cases = evaluation_set.get("cases", [])

        if not cases:
            raise ValueError(
                "Evaluation dataset contains no cases."
            )

        # Never optimize against an incomplete baseline.
        if baseline_report.get("status") == "in_progress":
            print(
                "\nBaseline evaluation is incomplete. "
                "Finish it before running optimization."
            )
            return

        if not baseline_report.get("results"):
            raise ValueError(
                "Baseline report contains no evaluation results."
            )

        if len(cases) != len(baseline_report["results"]):
            raise ValueError(
                "Baseline report does not contain results for every "
                "evaluation case. Complete the baseline evaluation first."
            )

        if baseline_report.get("status") not in (None, "completed"):
            raise ValueError(
                "Baseline evaluation is not marked completed."
            )

        baseline_failures = self.classify_failures(baseline_report)
        baseline_score = baseline_report.get("score_percentage", 0)

        print("Agent:", agent_spec.get("agent_name", "Generated Agent"))
        print("Baseline score:", baseline_score, "%")
        print("Baseline failures:", len(baseline_failures))
        print("Maximum iterations:", self.max_iterations)

        if not baseline_failures:
            print("\nNo failed cases. Optimization is unnecessary.")
            return

        iteration_log = {
            "agent_name": agent_spec.get(
                "agent_name", "Generated Agent"
            ),
            "agent_id": self.agent_id,
            "started_at": datetime.now().isoformat(),
            "baseline_score": baseline_score,
            "maximum_iterations": self.max_iterations,
            "iterations": [],
            "final_score": baseline_score,
            "improved": False,
            "status": "in_progress"
        }

        best_spec = copy.deepcopy(agent_spec)
        best_report = copy.deepcopy(baseline_report)
        best_score = baseline_score
        current_failures = baseline_failures

        os.makedirs(self.optimization_dir, exist_ok=True)

        self.save_json(
            self.iteration_log_path,
            iteration_log
        )

        # ----------------------------------------------
        # Dry run: no LLM calls
        # ----------------------------------------------

        if not execute:
            _, changes, addressed = self.apply_targeted_fixes(
                best_spec,
                current_failures
            )

            print("\nDRY RUN - NO LLM CALLS")
            print("=" * 50)
            print(json.dumps({
                "failures": current_failures,
                "proposed_changes": changes,
                "addressed_cases": addressed
            }, indent=4, ensure_ascii=False))

            print("\nNo agent or evaluation files were changed.")
            print("No Groq calls were made.")
            return

        # ----------------------------------------------
        # Actual optimization
        # ----------------------------------------------

        for iteration_number in range(
            1, self.max_iterations + 1
        ):
            print(
                f"\nOPTIMIZATION ITERATION "
                f"{iteration_number}/{self.max_iterations}"
            )

            candidate_spec, changes, addressed_cases = (
                self.apply_targeted_fixes(
                    best_spec,
                    current_failures
                )
            )

            if not changes or candidate_spec == best_spec:
                print("No new targeted changes. Stopping.")
                break

            checkpoint_name = f"iteration_{iteration_number}"

            print("\nRunning resumable candidate evaluation...")

            candidate_report = self.evaluate_agent(
                candidate_spec,
                evaluation_set,
                checkpoint_name
            )

            # Preserve partial results and stop. The next execution
            # resumes from this checkpoint.
            if candidate_report.get("status") != "completed":
                self.save_iteration_artifacts(
                    iteration_number,
                    candidate_spec,
                    candidate_report
                )

                iteration_log["status"] = "evaluation_in_progress"
                iteration_log["current_iteration"] = iteration_number
                iteration_log["last_checkpoint"] = self.checkpoint_path(
                    checkpoint_name
                )
                iteration_log["message"] = (
                    "Candidate evaluation is incomplete. "
                    "Run the optimizer again to resume it."
                )

                self.save_json(
                    self.iteration_log_path,
                    iteration_log
                )

                print(
                    "\nCandidate evaluation is incomplete. "
                    "Progress has been saved."
                )
                print(
                    "Run the same optimizer command again to resume."
                )
                return

            candidate_score = candidate_report.get(
                "score_percentage", 0
            )

            artifact_paths = self.save_iteration_artifacts(
                iteration_number,
                candidate_spec,
                candidate_report
            )

            comparison = self.compare_reports(
                before_report=best_report,
                after_report=candidate_report,
                addressed_cases=addressed_cases
            )

            iteration_entry = {
                "iteration": iteration_number,
                "timestamp": datetime.now().isoformat(),
                "before_score": best_score,
                "after_score": candidate_score,
                "score_improved": candidate_score > best_score,
                "changes": changes,
                "failures_addressed": addressed_cases,
                "fixed_cases": comparison["fixed_cases"],
                "regressed_cases": comparison["regressed_cases"],
                "before_failed": comparison["before_failed"],
                "after_failed": comparison["after_failed"],
                "accepted": comparison["accepted"],
                "acceptance_reason": comparison["reason"],
                "remaining_failures": self.classify_failures(
                    candidate_report
                ),
                "artifacts": artifact_paths,
                "reason": (
                    "Targeted corrections were applied based on "
                    "the previous evaluation failures."
                )
            }

            iteration_log["iterations"].append(iteration_entry)

            # Save the complete iteration record before deciding.
            self.save_json(
                self.iteration_log_path,
                iteration_log
            )

            if comparison["accepted"]:
                best_spec = candidate_spec
                best_report = candidate_report
                best_score = candidate_score

                self.save_json(
                    self.agent_spec_path,
                    best_spec
                )
                self.save_json(
                    self.evaluation_report_path,
                    best_report
                )

                print("\nCandidate accepted:", comparison["reason"])

                current_failures = self.classify_failures(best_report)

                if not current_failures:
                    print("\nAll evaluation cases passed.")
                    break

                print("Remaining failures:", len(current_failures))

            else:
                print("\nCandidate rejected:", comparison["reason"])
                print("Previous best specification preserved.")
                break

        iteration_log["final_score"] = best_score
        iteration_log["improved"] = best_score > baseline_score
        iteration_log["completed_at"] = datetime.now().isoformat()
        iteration_log["status"] = "completed"

        self.save_json(
            self.iteration_log_path,
            iteration_log
        )

        print("\nOPTIMIZATION SUMMARY")
        print("=" * 50)
        print("Baseline score:", baseline_score, "%")
        print("Final score:", best_score, "%")
        print("Improved:", iteration_log["improved"])
        print("Iterations:", len(iteration_log["iterations"]))
        print("Iteration log:", self.iteration_log_path)


# ==================================================
# 8. COMMAND-LINE ENTRY POINT
# ==================================================

def main():
    parser = argparse.ArgumentParser(
        description="ForgeAI Critic-Optimizer"
    )

    parser.add_argument(
        "--execute",
        action="store_true",
        help="Execute optimization. Without this flag, runs a dry run."
    )

    parser.add_argument(
        "--max-iterations",
        type=int,
        default=MAX_ITERATIONS,
        help="Maximum optimization iterations (maximum 3)."
    )

    parser.add_argument(
        "--agent-id",
        type=str,
        default=None,
        help=(
            "Agent ID. Uses artifacts/agents/<agent-id>/ "
            "when supplied; otherwise uses artifacts/."
        )
    )

    args = parser.parse_args()

    optimizer = CriticOptimizer(
        agent_id=args.agent_id,
        max_iterations=args.max_iterations
    )

    optimizer.run(execute=args.execute)


if __name__ == "__main__":
    main()
