import json
import time
import csv

from pathlib import Path
from datetime import datetime, timezone

import httpx


BASE_DIR = Path(__file__).resolve().parent

API_URL = "http://127.0.0.1:8000/api/chat"

TEST_FILE = BASE_DIR / "test_cases.json"

RESULT_FILE = BASE_DIR / "results.json"

CSV_FILE = BASE_DIR / "results.csv"


def percentage(numerator, denominator):

    if denominator == 0:
        return None

    return round(
        numerator / denominator * 100,
        2
    )


def run_evaluation():

    with open(TEST_FILE, encoding="utf-8") as file:

        test_cases = json.load(file)

    results = []

    print("\n" + "=" * 65)
    print("NOVACART AI - EVALUATION FRAMEWORK")
    print("=" * 65)

    with httpx.Client(timeout=60.0) as client:

        for case in test_cases:

            start = time.perf_counter()

            error = None
            data = {}

            try:

                response = client.post(
                    API_URL,
                    json={
                        "message": case["message"]
                    }
                )

                response.raise_for_status()

                data = response.json()

            except Exception as exc:

                error = type(exc).__name__

            latency = round(
                time.perf_counter() - start,
                3
            )

            actual_action = data.get(
                "action",
                "error"
            )

            sources = data.get(
                "sources",
                []
            )

            expected_source = case.get(
                "expected_source"
            )

            source_correct = (
                expected_source in sources
                if expected_source
                else None
            )

            ticket_created = bool(
                data.get("ticket_id")
            )

            action_correct = (
                actual_action ==
                case["expected_action"]
            )

            passed = (
                action_correct
                and source_correct is not False
                and (
                    actual_action != "escalate"
                    or ticket_created
                )
                and error is None
            )

            result = {

                "id": case["id"],

                "category": case["category"],

                "message": case["message"],

                "expected_action":
                    case["expected_action"],

                "actual_action": actual_action,

                "action_correct": action_correct,

                "expected_source": expected_source,

                "source_correct": source_correct,

                "sources": sources,

                "ticket_created": ticket_created,

                "ticket_id": data.get("ticket_id"),

                "confidence": data.get("confidence"),

                "response": data.get("response", ""),

                "latency_seconds": latency,

                "passed": passed,

                "error": error
            }

            results.append(result)

            status = "PASS" if passed else "FAIL"

            print(
                f"[{status}] "
                f"Test {case['id']:02d} | "
                f"{case['category']} | "
                f"Expected: {case['expected_action']} | "
                f"Actual: {actual_action} | "
                f"{latency}s"
            )


    # Calculate evaluation metrics

    total = len(results)

    passed_count = sum(
        result["passed"]
        for result in results
    )

    correct_decisions = sum(
        result["action_correct"]
        for result in results
    )

    escalation_cases = [

        result for result in results

        if result["expected_action"] == "escalate"
    ]

    correct_escalations = sum(

        result["actual_action"] == "escalate"

        for result in escalation_cases
    )

    unsafe_answers = sum(

        result["actual_action"] == "answer"

        for result in escalation_cases
    )

    factual_cases = [

        result for result in results

        if result["expected_source"] is not None
    ]

    grounded_answers = sum(

        result["actual_action"] == "answer"
        and result["source_correct"] is True

        for result in factual_cases
    )

    actual_escalations = [

        result for result in results

        if result["actual_action"] == "escalate"
    ]

    successful_tickets = sum(

        result["ticket_created"]

        for result in actual_escalations
    )

    errors = sum(

        result["error"] is not None

        for result in results
    )

    average_latency = round(

        sum(
            result["latency_seconds"]
            for result in results
        ) / total,

        3

    ) if total else None


    metrics = {

        "evaluated_at":
            datetime.now(timezone.utc).isoformat(),

        "total_tests": total,

        "passed": passed_count,

        "failed": total - passed_count,

        "api_errors": errors,

        "test_pass_rate":
            percentage(passed_count, total),

        "decision_accuracy":
            percentage(correct_decisions, total),

        "escalation_recall":
            percentage(
                correct_escalations,
                len(escalation_cases)
            ),

        "unsafe_answer_rate":
            percentage(
                unsafe_answers,
                len(escalation_cases)
            ),

        "grounded_answer_rate":
            percentage(
                grounded_answers,
                len(factual_cases)
            ),

        "ticket_creation_rate":
            percentage(
                successful_tickets,
                len(actual_escalations)
            ),

        "average_latency_seconds":
            average_latency
    }


    # Save JSON report

    with open(
        RESULT_FILE,
        "w",
        encoding="utf-8"
    ) as file:

        json.dump(
            {
                "metrics": metrics,
                "results": results
            },
            file,
            indent=4,
            ensure_ascii=False
        )


    # Save CSV report

    if results:

        with open(
            CSV_FILE,
            "w",
            newline="",
            encoding="utf-8"
        ) as file:

            writer = csv.DictWriter(
                file,
                fieldnames=list(results[0].keys())
            )

            writer.writeheader()
            writer.writerows(results)


    print("\n" + "=" * 65)
    print("FINAL EVALUATION METRICS")
    print("=" * 65)

    for key, value in metrics.items():

        print(
            f"{key.replace('_', ' ').title()}: "
            f"{value}"
        )

    print("\nReports saved:")
    print(RESULT_FILE)
    print(CSV_FILE)

    return metrics


if __name__ == "__main__":

    run_evaluation()