"""Evaluation runner for the Wikipedia QA system.

Usage: python -m evals.run_evals
"""

import concurrent.futures
import json
import sys
import os
import time

from dotenv import load_dotenv

load_dotenv()

MAX_WORKERS = int(os.getenv("EVAL_MAX_WORKERS", "1"))
CASE_DELAY = float(os.getenv("EVAL_CASE_DELAY", "0" if MAX_WORKERS <= 1 else "10"))

from src.agent import ask
from evals.cases import EVAL_CASES
from evals.dimensions import (
    score_accuracy,
    score_completeness,
    score_hallucination,
    score_source_usage,
    score_citation,
)


def evaluate_single_case(case, case_index: int) -> dict:
    """Evaluate a single case: ask the question, score all dimensions."""
    result = {"index": case_index}

    try:
        response = ask(case.question)
    except Exception as e:
        result.update({
            "question": case.question,
            "category": case.category,
            "error": str(e),
        })
        return result

    scores = {
        "accuracy": score_accuracy(case.question, response.answer, case.criteria),
        "completeness": score_completeness(case.question, response.answer, case.criteria),
        "source_usage": score_source_usage(response.searches, case.expected_search_count),
        "hallucination": score_hallucination(case.question, response.answer, response.searches, case.expected_search_count),
        "citation": score_citation(response.answer, response.searches),
    }

    result.update({
        "question": case.question,
        "category": case.category,
        "answer": response.answer,
        "searches": response.searches,
        "scores": scores,
        "criteria": case.criteria,
    })
    return result


def run_evals() -> None:
    total_cases = len(EVAL_CASES)
    delay_info = f", {CASE_DELAY}s delay" if CASE_DELAY > 0 else ""
    print(f"Running {total_cases} eval cases with {MAX_WORKERS} workers{delay_info}...\n")

    # Run all cases in parallel, staggering submissions to avoid rate limits
    with concurrent.futures.ThreadPoolExecutor(max_workers=MAX_WORKERS) as executor:
        futures = {}
        for i, case in enumerate(EVAL_CASES, 1):
            futures[executor.submit(evaluate_single_case, case, i)] = i
            print(f"  Submitted [{i}/{total_cases}] {case.question[:60]}...")
            if i < total_cases and CASE_DELAY > 0:
                time.sleep(CASE_DELAY)

        raw_results = []
        for future in concurrent.futures.as_completed(futures):
            r = future.result()
            idx = r["index"]
            if "error" in r:
                status = "ERROR"
            else:
                status = f"avg: {sum(r['scores'].values()) / len(r['scores']):.1f}"
            print(f"  Completed [{idx}/{total_cases}] {r['question'][:60]}... ({status})")
            raw_results.append(r)

    # Sort by original index for deterministic output
    raw_results.sort(key=lambda r: r["index"])

    # Aggregate results and print per-case scores
    results = []
    dimension_totals = {
        "accuracy": 0,
        "completeness": 0,
        "source_usage": 0,
        "hallucination": 0,
        "citation": 0,
    }

    print(f"\n{'=' * 70}")
    print("PER-CASE RESULTS")
    print(f"{'=' * 70}\n")

    for r in raw_results:
        print(f"[{r['index']}/{total_cases}] {r['category']}: {r['question']}")

        if "error" in r:
            print(f"  ERROR: {r['error']}")
            results.append({
                "question": r["question"],
                "category": r["category"],
                "error": r["error"],
            })
        else:
            scores = r["scores"]
            for dim, val in scores.items():
                dimension_totals[dim] += val
            avg = sum(scores.values()) / len(scores)
            print(f"  Scores: {scores}  (avg: {avg:.1f})")
            results.append({
                "question": r["question"],
                "category": r["category"],
                "answer": r["answer"],
                "searches": r["searches"],
                "scores": r["scores"],
                "criteria": r["criteria"],
            })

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
