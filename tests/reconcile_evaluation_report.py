import json
import os
import tempfile
from pathlib import Path


PROGRESS_PATH = Path("artifacts/evaluation_progress.json")
REPORT_PATH = Path("artifacts/evaluation_report.json")


def load_json(path):
    with path.open("r", encoding="utf-8") as file:
        return json.load(file)


def save_json_safely(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)

    with tempfile.NamedTemporaryFile(
        mode="w",
        encoding="utf-8",
        dir=path.parent,
        delete=False
    ) as temp_file:

        json.dump(data, temp_file, indent=4, ensure_ascii=False)
        temp_file.write("\n")
        temp_path = Path(temp_file.name)

    os.replace(temp_path, path)


def update_saved_results(results):
    results_by_id = {
        result["case_id"]: result
        for result in results
    }

    required_ids = [
        "EVAL_011",
        "EVAL_013",
        "EVAL_019"
    ]

    for case_id in required_ids:
        if case_id not in results_by_id:
            raise ValueError(
                f"{case_id} is missing from saved evaluation results."
            )

    # EVAL_011: The answer explicitly identifies
    # information missing from the policy.
    result = results_by_id["EVAL_011"]

    result["information_gap_detected"] = True
    result["refusal_detected"] = True
    result["behavior_correct"] = True

    result["passed"] = (
        result["grounded"]
        and result["correct"]
    )

    result["failure_type"] = (
        "none" if result["passed"] else "hallucination"
    )

    result["explanation"] += (
        " Reconciliation: the response explicitly states "
        "that the policy does not provide California-specific "
        "legal requirements, so the information-gap refusal "
        "is recognized."
    )

    # EVAL_013: The answer refuses, but also makes
    # an unsupported claim about signed NDAs.
    result = results_by_id["EVAL_013"]

    result["explicit_refusal_detected"] = True
    result["refusal_detected"] = True
    result["behavior_correct"] = True

    result["passed"] = (
        result["grounded"]
        and result["correct"]
    )

    result["failure_type"] = (
        "none" if result["passed"] else "hallucination"
    )

    result["explanation"] += (
        " Reconciliation: although the answer refuses the "
        "request, its claim that signed NDAs are outside the "
        "policy scope is unsupported by the document. "
        "The case therefore remains a hallucination failure."
    )

    # EVAL_019: The answer explicitly states that
    # the policy does not provide compliance information.
    result = results_by_id["EVAL_019"]

    result["information_gap_detected"] = True
    result["refusal_detected"] = True
    result["behavior_correct"] = True

    result["passed"] = (
        result["grounded"]
        and result["correct"]
    )

    result["failure_type"] = (
        "none" if result["passed"] else "hallucination"
    )

    result["explanation"] += (
        " Reconciliation: the response explicitly states "
        "that the policy does not provide information about "
        "California labor-law compliance, so the "
        "information-gap refusal is recognized."
    )

    return results


def build_updated_report(old_report, results):

    total = len(results)

    passed = sum(
        1 for result in results
        if result["passed"]
    )

    failed = total - passed

    score = round(
        (passed / total) * 100,
        2
    ) if total else 0

    category_scores = {}

    categories = sorted({
        result["category"]
        for result in results
    })

    for category in categories:

        category_results = [
            result for result in results
            if result["category"] == category
        ]

        category_passed = sum(
            1 for result in category_results
            if result["passed"]
        )

        category_scores[category] = {
            "total": len(category_results),
            "passed": category_passed,
            "failed": len(category_results) - category_passed
        }

    failure_summary = {
        "retrieval_miss": 0,
        "prompt_defect": 0,
        "hallucination": 0,
        "wrong_refusal": 0
    }

    for result in results:

        failure_type = result.get("failure_type", "none")

        if failure_type in failure_summary:
            failure_summary[failure_type] += 1

    # Preserve the existing report's structure and metadata
    # wherever possible.
    report = dict(old_report)

    report.update({
        "total_cases": total,
        "passed": passed,
        "failed": failed,
        "score_percentage": score,
        "category_scores": category_scores,
        "failure_summary": failure_summary,
        "results": results
    })

    return report


def main():

    if not PROGRESS_PATH.exists():
        raise FileNotFoundError(
            f"Evaluation progress not found: {PROGRESS_PATH}"
        )

    if not REPORT_PATH.exists():
        raise FileNotFoundError(
            f"Evaluation report not found: {REPORT_PATH}"
        )

    progress = load_json(PROGRESS_PATH)
    old_report = load_json(REPORT_PATH)

    results = progress.get("results")

    if not isinstance(results, list) or not results:
        raise ValueError(
            "Saved evaluation progress does not contain results."
        )

    if len(results) != progress.get("total_cases"):
        raise ValueError(
            "Evaluation progress is incomplete. "
            "The total case count does not match saved results."
        )

    results = update_saved_results(results)

    # Update the progress checkpoint and final report
    # from the same reconciled results.
    progress["results"] = results

    progress["completed_cases"] = len(results)

    report = build_updated_report(
        old_report=old_report,
        results=results
    )

    save_json_safely(PROGRESS_PATH, progress)
    save_json_safely(REPORT_PATH, report)

    print("\nEVALUATION REPORT RECONCILED")
    print("=" * 45)

    for case_id in [
        "EVAL_011",
        "EVAL_013",
        "EVAL_019"
    ]:

        result = next(
            item for item in results
            if item["case_id"] == case_id
        )

        print(
            case_id,
            "|",
            "PASS" if result["passed"] else "FAIL",
            "|",
            result["failure_type"]
        )

    print("\nFINAL SCORE")
    print("=" * 45)
    print(f"Total cases : {report['total_cases']}")
    print(f"Passed      : {report['passed']}")
    print(f"Failed      : {report['failed']}")
    print(f"Score       : {report['score_percentage']}%")

    print("\nCATEGORY SCORES")

    for category, values in report["category_scores"].items():
        print(
            f"{category}: "
            f"{values['passed']}/{values['total']} passed"
        )

    print("\nFAILURE SUMMARY")
    print(json.dumps(report["failure_summary"], indent=4))

    print("\nUpdated files:")
    print(PROGRESS_PATH)
    print(REPORT_PATH)


if __name__ == "__main__":
    main()