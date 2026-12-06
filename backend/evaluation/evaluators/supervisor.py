import json
from pathlib import Path

from app.features.ai.supervisor.agent import create_supervisor_agent


DATASET_PATH = (
    Path(__file__).resolve().parents[1]
    / "datasets"
    / "supervisor.json"
)


def run_supervisor_evaluation():

    with open(DATASET_PATH, "r", encoding="utf-8") as file:
        dataset = json.load(file)

    supervisor = create_supervisor_agent()

    results = []

    print(f"\nRunning dataset: {dataset['dataset_name']}")
    print(f"Version: {dataset['version']}")
    print(f"Total cases: {len(dataset['cases'])}\n")

    for case in dataset["cases"]:

        print(f"Running {case['id']}: {case['query']}")

        decision = supervisor.invoke(
            {"user_query": case["query"]}
        )

        predicted = decision.specialist.value
        expected = case["expected_specialist"]

        passed = predicted == expected

        result = {
            "id": case["id"],
            "category": case["category"],
            "expected": expected,
            "predicted": predicted,
            "passed": passed,
        }

        results.append(result)

        print(f"Expected: {expected}")
        print(f"Predicted: {predicted}")
        print(f"Result: {'PASS' if passed else 'FAIL'}\n")

    total = len(results)
    passed_count = sum(result["passed"] for result in results)

    accuracy = (
        (passed_count / total) * 100
        if total
        else 0
    )

    print("=" * 50)
    print("SUPERVISOR EVALUATION SUMMARY")
    print("=" * 50)

    print(f"Total cases: {total}")
    print(f"Passed: {passed_count}")
    print(f"Failed: {total - passed_count}")
    print(f"Routing accuracy: {accuracy:.2f}%")

    print("\nCATEGORY-WISE RESULTS")

    categories = {}

    for result in results:
        category = result["category"]

        if category not in categories:
            categories[category] = {
                "total": 0,
                "passed": 0,
            }

        categories[category]["total"] += 1

        if result["passed"]:
            categories[category]["passed"] += 1

    for category, stats in categories.items():

        category_accuracy = (
            stats["passed"] / stats["total"]
        ) * 100

        print(
            f"{category}: "
            f"{stats['passed']}/{stats['total']} "
            f"({category_accuracy:.2f}%)"
        )

    return results
