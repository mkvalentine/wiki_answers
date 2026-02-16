"""Evaluation runner for the Wikipedia QA system.

Usage: python -m evals.run_evals
"""

import json
import sys
import os

from dotenv import load_dotenv

load_dotenv()

from src.agent import ask
from evals.cases import EVAL_CASES
from evals.dimensions import (
    score_accuracy,
    score_completeness,
    score_hallucination,
    score_source_usage,
    score_citation,
)


def run_evals() -> None:
    results = []
    dimension_totals = {
        "accuracy": 0,
        "completeness": 0,
        "source_usage": 0,
        "hallucination": 0,
        "citation": 0,
    }
    total_cases = len(EVAL_CASES)

    print(f"Running {total_cases} eval cases...\n")

    for i, case in enumerate(EVAL_CASES, 1):
        print(f"[{i}/{total_cases}] {case.category}: {case.question}")

        try:
            response = ask(case.question)
        except Exception as e:
            print(f"  ERROR: {e}")
            results.append({
                "question": case.question,
                "category": case.category,
                "error": str(e),
            })
            continue

        # Score each dimension
        accuracy = score_accuracy(case.question, response.answer, case.criteria)
        completeness = score_completeness(case.question, response.answer, case.criteria)
        hallucination = score_hallucination(
            case.question, response.answer, response.searches
        )
        source_usage = score_source_usage(
            response.searches, case.expected_search_count
        )
        citation = score_citation(response.answer, response.searches)

        scores = {
            "accuracy": accuracy,
            "completeness": completeness,
            "source_usage": source_usage,
            "hallucination": hallucination,
            "citation": citation,
        }

        for dim, val in scores.items():
            dimension_totals[dim] += val

        result = {
            "question": case.question,
            "category": case.category,
            "answer": response.answer,
            "searches": response.searches,
            "scores": scores,
            "criteria": case.criteria,
        }
        results.append(result)

        avg = sum(scores.values()) / len(scores)
        print(f"  Scores: {scores}  (avg: {avg:.1f})")

    # Summary table
    scored_cases = [r for r in results if "scores" in r]
    n = len(scored_cases)

    print(f"\n{'=' * 70}")
    print("SUMMARY")
    print(f"{'=' * 70}")

    if n > 0:
        # Per-dimension averages
        print(f"\n{'Dimension':<20} {'Average':>10}")
        print("-" * 30)
        for dim in dimension_totals:
            avg = dimension_totals[dim] / n
            print(f"{dim:<20} {avg:>10.2f}")

        overall = sum(dimension_totals.values()) / (n * len(dimension_totals))
        print(f"\n{'Overall average:':<20} {overall:>10.2f}")

        # Per-category averages
        categories = {}
        for r in scored_cases:
            cat = r["category"]
            if cat not in categories:
                categories[cat] = []
            cat_avg = sum(r["scores"].values()) / len(r["scores"])
            categories[cat].append(cat_avg)

        print(f"\n{'Category':<25} {'Avg Score':>10} {'Cases':>8}")
        print("-" * 43)
        for cat, avgs in sorted(categories.items()):
            cat_avg = sum(avgs) / len(avgs)
            print(f"{cat:<25} {cat_avg:>10.2f} {len(avgs):>8}")

    print(f"\nTotal cases: {total_cases}, Scored: {n}, Errors: {total_cases - n}")

    # Save results
    output_path = os.path.join(os.path.dirname(__file__), "results.json")
    with open(output_path, "w") as f:
        json.dump(results, f, indent=2)
    print(f"\nDetailed results saved to {output_path}")


if __name__ == "__main__":
    run_evals()
