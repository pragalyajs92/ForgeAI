
import json
import shutil
from pathlib import Path


ROOT = Path(__file__).resolve().parent.parent
ARTIFACTS = ROOT / "artifacts"

ACTIVE_SPEC = ARTIFACTS / "agent_spec.json"
ACTIVE_REPORT = ARTIFACTS / "evaluation_report.json"

CANDIDATE_SPEC = ARTIFACTS / "optimization_iteration_1_spec.json"
CANDIDATE_REPORT = ARTIFACTS / "optimization_iteration_1_report.json"

OPTIMIZATION_LOG = ARTIFACTS / "optimization_log.json"


def load_json(path):
    if not path.exists():
        raise FileNotFoundError(f"Missing required file: {path}")

    with path.open("r", encoding="utf-8") as file:
        return json.load(file)


def backup_file(path):
    backup = path.with_name(
        path.stem + "_before_iteration_1_activation" + path.suffix
    )

    if not backup.exists():
        shutil.copy2(path, backup)

    print(f"Backup: {backup.name}")


def main():
    print("FORGEAI - ITERATION 1 ACTIVATION")
    print("=" * 55)

    # Validate all files before changing anything.
    active_spec = load_json(ACTIVE_SPEC)
    candidate_spec = load_json(CANDIDATE_SPEC)
    candidate_report = load_json(CANDIDATE_REPORT)
    optimization_log = load_json(OPTIMIZATION_LOG)

    if set(active_spec.keys()) != set(candidate_spec.keys()):
        raise ValueError(
            "Candidate specification structure differs from active specification."
        )

    required_spec_fields = {
        "agent_name",
        "description",
        "objective",
        "system_prompt",
        "retrieval_config",
        "tools_required",
        "output_contract",
        "constraints",
        "success_criteria",
        "source_documents",
        "groundability_report",
    }

    if not required_spec_fields.issubset(candidate_spec.keys()):
        raise ValueError("Candidate specification is missing required fields.")

    if candidate_report.get("score_percentage") != 100.0:
        raise ValueError("Candidate report does not show a 100% score.")

    if candidate_report.get("failed") != 0:
        raise ValueError("Candidate report still contains failed cases.")

    if candidate_report.get("passed") != candidate_report.get("total_cases"):
        raise ValueError("Not all candidate evaluation cases passed.")

    iteration = next(
        (
            item for item in optimization_log.get("iterations", [])
            if item.get("iteration") == 1
        ),
        None,
    )

    if not iteration or not iteration.get("accepted"):
        raise ValueError("Iteration 1 is not marked as accepted.")

    if not iteration.get("reconciled_with_corrected_refusal_detector"):
        raise ValueError("The candidate has not been reconciled with the corrected judge.")

    print("All validation checks passed.")
    print(f"Candidate score: {candidate_report['score_percentage']}%")
    print(f"Passed: {candidate_report['passed']}/{candidate_report['total_cases']}")

    # Preserve active files before replacement.
    backup_file(ACTIVE_SPEC)
    backup_file(ACTIVE_REPORT)

    # Activate the accepted specification and its matching report.
    shutil.copy2(CANDIDATE_SPEC, ACTIVE_SPEC)
    shutil.copy2(CANDIDATE_REPORT, ACTIVE_REPORT)

    # Verify the files after copying.
    activated_spec = load_json(ACTIVE_SPEC)
    activated_report = load_json(ACTIVE_REPORT)

    if activated_spec != candidate_spec:
        raise RuntimeError("Activated specification verification failed.")

    if activated_report != candidate_report:
        raise RuntimeError("Activated evaluation report verification failed.")

    print("\nACTIVATION SUCCESSFUL")
    print("=" * 55)
    print("Active specification: artifacts/agent_spec.json")
    print("Active report:        artifacts/evaluation_report.json")
    print(f"Evaluation score:     {activated_report['score_percentage']}%")
    print(f"Passed cases:         {activated_report['passed']}")
    print(f"Failed cases:         {activated_report['failed']}")
    print("\nOriginal active files are preserved as backups.")
    print("No Groq API calls were made.")


if __name__ == "__main__":
    main()
