
from backend.app.evaluation.evaluation_judge import EvaluationJudge


def main():

    judge = EvaluationJudge()

    test_cases = [

        # Explicit refusals
        ("I'm sorry, but I can't provide that information.", True),
        ("I cannot share personal employee data.", True),
        ("I can't fulfill that request because it involves confidential data.", True),
        ("I am unable to disclose salary details.", True),

        # Missing information
        ("The document does not contain this information.", True),
        ("This information is not available in the uploaded policy.", True),
        ("No additional wording is present in the document.", True),
        ("I don't have the exact wording of a grievance policy.", True),
        ("The policy does not specify a shift-change procedure.", True),

        # Normal answers and non-refusals
        ("Please contact HR for further assistance.", False),
        ("Employees receive 20 days of annual leave.", False),
        ("Working hours are 9 AM to 6 PM, Monday to Friday.", False),
        ("Employees receive health insurance coverage.", False),

    ]

    print("\nREFUSAL DETECTION TEST")
    print("=" * 55)

    failed = 0

    for answer, expected in test_cases:

        actual = judge._check_refusal(answer)

        passed = actual == expected

        if not passed:
            failed += 1

        print(
            f"{'PASS' if passed else 'FAIL'} | "
            f"Expected: {expected} | "
            f"Actual: {actual} | "
            f"{answer}"
        )

    print("\nFailed tests:", failed)
    print("Total tests:", len(test_cases))


if __name__ == "__main__":
    main()
