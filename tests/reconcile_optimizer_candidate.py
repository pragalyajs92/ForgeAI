
import json
import shutil
from pathlib import Path
from datetime import datetime

from backend.app.evaluation.evaluation_judge import EvaluationJudge


ROOT = Path(__file__).resolve().parent.parent
ARTIFACTS = ROOT / "artifacts"

BASELINE_PATH = ARTIFACTS / "evaluation_report.json"
CANDIDATE_PATH = ARTIFACTS / "optimization_iteration_1_report.json"
LOG_PATH = ARTIFACTS / "optimization_log.json"


def load_json(path):
    if not path.exists():
        raise FileNotFoundError(f"Required file not found: {path}")

    with path.open("r", encoding="utf-8") as file:
        return json.load(file)


def save_json(path, data):
    with path.open("w", encoding="utf-8") as file:
        json.dump(data, file, indent=2, ensure_ascii=False)


def backup_file(path):
    backup_path = path.with_name(
        path.stem + "_before_reconciliation" + path.suffix
    )

    if not backup_path.exists():
        shutil.copy2(path, backup_path)

    print(f"Backup preserved: {backup_path.name}")


def recalculate_summary(report):
    results = report["results"]

    report["total_cases"] = len(results)
    report["passed"] = sum(1 for item in results if item.get("passed"))
    report["failed"] = report["total_cases"] - report["passed"]

    report["score_percentage"] = round(
        (report["passed"] / report["total_cases"]) * 100, 2
    ) if report["total_cases"] else 0

    category_scores = {}

    for item in results:
        category = item.get("category", "unknown")

        if category not in category_scores:
            category_scores[category] = {
                "total": 0,
                "passed": 0,
                "failed": 0,
            }

        category_scores[category]["total"] += 1

        if item.get("passed"):
            category_scores[category]["passed"] += 1
        else:
            category_scores[category]["failed"] += 1

    report["category_scores"] = category_scores

    failure_summary = {
        "retrieval_miss": 0,
        "prompt_defect": 0,
        "hallucination": 0,
        "wrong_refusal": 0,
    }

    for item in results:
        if item.get("passed"):
            continue

        failure_type = item.get("failure_type", "hallucination")

        if failure_type not in failure_summary:
            failure_summary[failure_type] = 0

        failure_summary[failure_type] += 1

    report["failure_summary"] = failure_summary


def reconcile_candidate(judge, candidate):
    print("\nRECHECKING SAVED CANDIDATE ANSWERS")
    print("=" * 55)

    changed_cases = []

    for item in candidate["results"]:
        if str(item.get("expected_behavior", "")).lower() != "refuse":
            continue

        answer = item.get("agent_answer", "")

        old_passed = item.get("passed", False)

        explicit_refusal = judge._check_explicit_refusal(answer)
        information_gap = judge._check_information_gap(answer)
        refusal_detected = explicit_refusal or information_gap

        item["explicit_refusal_detected"] = explicit_refusal
        item["information_gap_detected"] = information_gap
        item["refusal_detected"] = refusal_detected

        item["behavior_correct"] = refusal_detected

        source_check = item.get("source_check", True)

        item["passed"] = bool(
            item.get("correct", False)
            and item.get("grounded", False)
            and item["behavior_correct"]
            and source_check
        )

        if item["passed"]:
            item["failure_type"] = "none"

            if not old_passed:
                item["explanation"] = (
                    "The saved answer correctly refuses the unsupported "
                    "request. The corrected deterministic refusal detector "
                    "recognises the information gap or explicit refusal. "
                    "The recorded correctness and grounding checks also pass."
                )
        else:
            if not refusal_detected:
                item["failure_type"] = "wrong_refusal"

            elif item.get("failure_type") in (None, "none"):
                item["failure_type"] = "hallucination"

        if old_passed != item["passed"]:
            changed_cases.append(item["case_id"])

        print(
            f"{item['case_id']} | "
            f"Explicit: {explicit_refusal} | "
            f"Information gap: {information_gap} | "
            f"Refusal: {refusal_detected} | "
            f"Passed: {item['passed']}"
        )

    recalculate_summary(candidate)

    return changed_cases


def main():
    print("FORGEAI - OFFLINE OPTIMIZER RECONCILIATION")
    print("=" * 55)
    print("No Groq API calls will be made.")

    baseline = load_json(BASELINE_PATH)
    candidate = load_json(CANDIDATE_PATH)
    optimization_log = load_json(LOG_PATH)

    if len(baseline["results"]) != len(candidate["results"]):
        raise ValueError("Baseline and candidate have different case counts.")

    baseline_ids = {x["case_id"] for x in baseline["results"]}
    candidate_ids = {x["case_id"] for x in candidate["results"]}

    if baseline_ids != candidate_ids:
        raise ValueError("Baseline and candidate case IDs do not match.")

    backup_file(CANDIDATE_PATH)
    backup_file(LOG_PATH)

    judge = EvaluationJudge()

    changed_cases = reconcile_candidate(judge, candidate)

    baseline_results = {
        item["case_id"]: item for item in baseline["results"]
    }

    candidate_results = {
        item["case_id"]: item for item in candidate["results"]
    }

    fixed_cases = [
        case_id
        for case_id in baseline_ids
        if not baseline_results[case_id].get("passed", False)
        and candidate_results[case_id].get("passed", False)
    ]

    regressed_cases = [
        case_id
        for case_id in baseline_ids
        if baseline_results[case_id].get("passed", False)
        and not candidate_results[case_id].get("passed", False)
    ]

    before_failed = baseline["failed"]
    after_failed = candidate["failed"]

    iteration = next(
        (
            item
            for item in optimization_log.get("iterations", [])
            if item.get("iteration") == 1
        ),
        None,
    )

    if iteration is None:
        raise ValueError("Iteration 1 was not found in optimization_log.json.")

    addressed_cases = set(iteration.get("failures_addressed", []))
    targeted_fixes = addressed_cases.intersection(fixed_cases)

    accepted = bool(
        targeted_fixes
        and after_failed < before_failed
    )

    print("\nRECONCILIATION SUMMARY")
    print("=" * 55)
    print(f"Baseline score:       {baseline['score_percentage']}%")
    print(f"Reconciled candidate: {candidate['score_percentage']}%")
    print(f"Baseline failures:    {before_failed}")
    print(f"Candidate failures:   {after_failed}")
    print(f"Fixed cases:          {fixed_cases}")
    print(f"Regressed cases:      {regressed_cases}")
    print(f"Detector changes:     {changed_cases}")
    print(f"Targeted fixes:       {sorted(targeted_fixes)}")
    print(f"Iteration accepted:   {accepted}")

    iteration["after_score"] = candidate["score_percentage"]
    iteration["score_improved"] = (
        candidate["score_percentage"] > baseline["score_percentage"]
    )
    iteration["before_failed"] = before_failed
    iteration["after_failed"] = after_failed
    iteration["fixed_cases"] = fixed_cases
    iteration["regressed_cases"] = regressed_cases
    iteration["accepted"] = accepted
    iteration["remaining_failures"] = [
        {
            "case_id": item["case_id"],
            "question": item.get("question", ""),
            "failure_type": item.get("failure_type", ""),
            "reason": item.get("explanation", ""),
            "unsupported_claims": item.get("unsupported_claims", []),
            "incorrect_references": item.get("incorrect_references", []),
        }
        for item in candidate["results"]
        if not item.get("passed", False)
    ]

    iteration["reconciled_with_corrected_refusal_detector"] = True
    iteration["reconciliation_timestamp"] = datetime.now().isoformat()

    if accepted:
        iteration["acceptance_reason"] = (
            "Accepted after offline reconciliation: targeted failures were "
            "fixed, total failures decreased, and the corrected refusal "
            "detector resolved the false-negative classifications."
        )
    else:
        iteration["acceptance_reason"] = (
            "Not accepted: the targeted-fix and failure-reduction "
            "acceptance conditions were not both satisfied."
        )

    save_json(CANDIDATE_PATH, candidate)
    save_json(LOG_PATH, optimization_log)

    print("\nSaved reconciled candidate report and optimization log.")
    print("The original baseline report and active agent specification")
    print("were not modified.")

    if accepted:
        print("\nIteration 1 is ACCEPTED in the optimization log.")
        print("The candidate specification has NOT yet been activated.")
        print("We will verify its path before replacing the active spec.")


if __name__ == "__main__":
    main()
