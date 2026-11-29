
import hashlib
import json
import os

from backend.app.evaluation.evaluation_judge import EvaluationJudge


PROGRESS_PATH = "artifacts/evaluation_progress.json"
REPORT_PATH = "artifacts/evaluation_report.json"

EVALUATION_VERSION = "judge-v2-2026-11-28"


def create_fingerprint(data):
    """Create a SHA-256 fingerprint for the agent and evaluation dataset."""

    serialized = json.dumps(
        data,
        sort_keys=True,
        ensure_ascii=False
    )

    return hashlib.sha256(
        serialized.encode("utf-8")
    ).hexdigest()


def save_json(path, data):
    """Save JSON safely using a temporary file."""

    temp_path = path + ".tmp"

    with open(
        temp_path,
        "w",
        encoding="utf-8"
    ) as file:
        json.dump(
            data,
            file,
            indent=4,
            ensure_ascii=False
        )

    os.replace(temp_path, path)


def build_report(results, agent_spec):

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

    for category in [
        "answerable",
        "must_refuse",
        "edge_case"
    ]:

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

    failure_summary = {}

    for result in results:

        failure_type = result.get(
            "failure_type",
            "unknown"
        )

        if failure_type != "none":
            failure_summary[failure_type] = (
                failure_summary.get(failure_type, 0) + 1
            )

    return {
        "agent_name": agent_spec.get(
            "agent_name",
            "Generated Agent"
        ),
        "total_cases": total,
        "passed": passed,
        "failed": failed,
        "score_percentage": score,
        "category_scores": category_scores,
        "failure_summary": failure_summary,
        "results": results
    }


def main():

    os.makedirs("artifacts", exist_ok=True)

    # Load agent specification.
    with open(
        "artifacts/agent_spec.json",
        "r",
        encoding="utf-8"
    ) as file:
        agent_spec = json.load(file)

    # Load evaluation dataset.
    with open(
        "artifacts/evaluation_set.json",
        "r",
        encoding="utf-8"
    ) as file:
        evaluation_set = json.load(file)

    cases = evaluation_set.get("cases", [])

    if not cases:
        raise ValueError("Evaluation dataset contains no cases.")

    # Create fingerprint only after loading both files.
    evaluation_signature = create_fingerprint({
        "version": EVALUATION_VERSION,
        "agent_spec": agent_spec,
        "evaluation_set": evaluation_set
    })

    print("Agent:", agent_spec["agent_name"])
    print("Test cases:", len(cases))

    # Load previous progress if available.
    results_by_id = {}

    if os.path.exists(PROGRESS_PATH):

        with open(
            PROGRESS_PATH,
            "r",
            encoding="utf-8"
        ) as file:
            progress = json.load(file)

        # Prevent accidentally using results from another
        # agent specification, dataset, or evaluation version.
        saved_case_ids = progress.get("case_ids", [])

        current_case_ids = [
            case["id"] for case in cases
        ]

        if (
            progress.get("agent_name") == agent_spec["agent_name"]
            and saved_case_ids == current_case_ids
            and progress.get("evaluation_signature") == evaluation_signature
        ):

            results_by_id = {
                result["case_id"]: result
                for result in progress.get("results", [])
            }

            print(
                "\nResuming previous evaluation:",
                len(results_by_id),
                "cases already saved."
            )

        else:
            print(
                "\nPrevious progress does not match "
                "this agent, dataset, or evaluation version."
            )

            print("Starting a fresh evaluation.")

    judge = EvaluationJudge()

    # Run only cases that have not been saved.
    for index, case in enumerate(cases, start=1):

        case_id = case["id"]

        if case_id in results_by_id:
            print(
                f"\nSkipping {case_id}: already completed."
            )
            continue

        print(
            f"\nEvaluating case {index}/{len(cases)}: "
            f"{case_id}"
        )

        result = judge.evaluate_case(
            case=case,
            agent_spec=agent_spec
        )

        results_by_id[case_id] = result

        # Keep results in the same order as the dataset.
        ordered_results = [
            results_by_id[item["id"]]
            for item in cases
            if item["id"] in results_by_id
        ]

        # Save progress immediately after each completed case.
        save_json(
            PROGRESS_PATH,
            {
                "agent_name": agent_spec["agent_name"],
                "evaluation_signature": evaluation_signature,
                "case_ids": [
                    item["id"] for item in cases
                ],
                "completed_cases": len(ordered_results),
                "total_cases": len(cases),
                "results": ordered_results
            }
        )

        print(
            "Result:",
            "PASS" if result["passed"] else "FAIL"
        )

        if not result["passed"]:
            print(
                "Failure type:",
                result.get("failure_type")
            )

        print(
            f"Progress saved: "
            f"{len(ordered_results)}/{len(cases)}"
        )

    # Build the final report after every case is complete.
    ordered_results = [
        results_by_id[item["id"]]
        for item in cases
    ]

    report = build_report(
        results=ordered_results,
        agent_spec=agent_spec
    )

    save_json(REPORT_PATH, report)

    print("\nFINAL EVALUATION REPORT")
    print("=" * 45)

    print("Total cases:", report["total_cases"])
    print("Passed:", report["passed"])
    print("Failed:", report["failed"])
    print("Overall score:", report["score_percentage"], "%")

    print("\nCategory results:")

    for category, result in report["category_scores"].items():
        print(
            f"{category}: "
            f"{result['passed']}/{result['total']} passed"
        )

    print("\nFailure summary:")

    for failure, count in report["failure_summary"].items():
        print(f"{failure}: {count}")

    print("\nProgress saved to:", PROGRESS_PATH)
    print("Final report saved to:", REPORT_PATH)


if __name__ == "__main__":
    main()
