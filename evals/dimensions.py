"""Scoring dimensions for evaluating agent responses.

Each dimension is scored 1-5. LLM-judge dimensions use a separate Claude call.
Heuristic dimensions inspect the response data directly.
"""

from __future__ import annotations

import os
import re

import anthropic
from dotenv import load_dotenv

load_dotenv()

MODEL = os.getenv("ANTHROPIC_MODEL", "claude-sonnet-4-20250514")


def _llm_judge(prompt: str) -> int:
    """Call Claude to score a dimension. Returns an integer 1-5."""
    client = anthropic.Anthropic()
    response = client.messages.create(
        model=MODEL,
        system=(
            "You are an evaluation judge. Score the answer on the given dimension. "
            "Reply with ONLY a single integer from 1 to 5, where 1 is worst and 5 is best. "
            "Do not include any other text."
        ),
        messages=[{"role": "user", "content": prompt}],
        max_tokens=8,
    )
    text = response.content[0].text.strip()
    match = re.search(r"[1-5]", text)
    return int(match.group()) if match else 3


def score_accuracy(question: str, answer: str, criteria: list[str]) -> int:
    """LLM-judge: Are the stated facts correct?"""
    criteria_text = "\n".join(f"- {c}" for c in criteria)
    prompt = (
        f"Question: {question}\n\n"
        f"Answer: {answer}\n\n"
        f"Expected criteria (treat these as ground truth):\n{criteria_text}\n\n"
        f"Score the ACCURACY of this answer from 1-5. "
        f"Does the answer state facts that are consistent with the criteria above? "
        f"Use the criteria as your source of truth, not your own knowledge."
    )
    return _llm_judge(prompt)


def score_completeness(question: str, answer: str, criteria: list[str]) -> int:
    """LLM-judge: Does the answer address all parts of the question?"""
    criteria_text = "\n".join(f"- {c}" for c in criteria)
    prompt = (
        f"Question: {question}\n\n"
        f"Answer: {answer}\n\n"
        f"Expected criteria:\n{criteria_text}\n\n"
        f"Score the COMPLETENESS of this answer from 1-5. "
        f"Does it address all parts of the question and satisfy the criteria?"
    )
    return _llm_judge(prompt)


def score_hallucination(
    question: str, answer: str, search_results: list[dict],
    expected_search_count: int | None = None,
) -> int:
    """LLM-judge: Does the answer stay grounded in retrieved content?"""
    if not search_results and expected_search_count == 0:
        # No searches expected — evaluate reasonableness, not source groundedness
        prompt = (
            f"Question: {question}\n\n"
            f"Answer: {answer}\n\n"
            f"This question was answered without external sources (no lookup was needed). "
            f"Score from 1-5 whether the answer is reasonable and avoids fabrication. "
            f"5 = accurate and well-reasoned, 1 = contains fabricated or clearly wrong claims."
        )
        return _llm_judge(prompt)

    sources = "\n\n".join(
        f"Search '{s['query']}':\n{s['result']}" for s in search_results
    )
    if not sources:
        sources = "(No searches were performed)"
    prompt = (
        f"Question: {question}\n\n"
        f"Retrieved sources:\n{sources}\n\n"
        f"Answer: {answer}\n\n"
        f"Score GROUNDEDNESS from 1-5. "
        f"Does the answer stay grounded in the retrieved content? "
        f"5 = fully grounded, 1 = mostly fabricated claims not in sources."
    )
    return _llm_judge(prompt)


def score_source_usage(
    searches: list[dict], expected_search_count: int | None
) -> int:
    """Heuristic: Did the agent search an appropriate number of times?"""
    actual = len(searches)
    if expected_search_count is None:
        return 5 if actual >= 1 else 3

    if expected_search_count == 0:
        # Should not have searched
        if actual == 0:
            return 5
        elif actual <= 1:
            return 3
        else:
            return 1

    # expected_search_count > 0
    if actual == 0:
        return 1
    elif actual >= expected_search_count:
        return 5
    elif actual >= expected_search_count - 1:
        return 4
    else:
        return 2


def score_citation(answer: str, searches: list[dict]) -> int:
    """Heuristic: Does the answer mention which Wikipedia articles it drew from?"""
    if not searches:
        # No searches means no citations needed
        return 5

    # Check if any search query terms or article-like references appear in the answer
    answer_lower = answer.lower()
    cited = 0
    for s in searches:
        query_words = s["query"].lower().split()
        # Check if the query topic is mentioned in the answer
        if any(word in answer_lower for word in query_words if len(word) > 3):
            cited += 1

    # Also check for explicit citation patterns
    has_explicit_citation = bool(
        re.search(r"(according to|wikipedia|source|article)", answer_lower)
    )

    if has_explicit_citation and cited >= len(searches):
        return 5
    elif cited >= len(searches):
        return 4
    elif cited > 0 or has_explicit_citation:
        return 3
    else:
        return 1
