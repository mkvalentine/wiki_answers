"""Evaluation test cases for the Wikipedia QA system."""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class EvalCase:
    question: str
    criteria: list[str]
    category: str
    expected_search_count: int | None = None  # None = any number is fine


EVAL_CASES: list[EvalCase] = [
    # --- Simple factual ---
    EvalCase(
        question="What is the capital of France?",
        criteria=["States that Paris is the capital of France"],
        category="simple_factual",
        expected_search_count=1,
    ),
    EvalCase(
        question="Who wrote Hamlet?",
        criteria=[
            "Identifies William Shakespeare as the author",
            "Mentions it is a play/tragedy",
        ],
        category="simple_factual",
        expected_search_count=1,
    ),

    # --- Multi-entity comparison ---
    EvalCase(
        question="Compare the populations of Tokyo and New York City.",
        criteria=[
            "Provides population figures for Tokyo",
            "Provides population figures for New York City",
            "Makes some comparison between the two",
        ],
        category="multi_entity",
        expected_search_count=2,
    ),
    EvalCase(
        question="What are the differences between Python and Java as programming languages?",
        criteria=[
            "Discusses Python characteristics",
            "Discusses Java characteristics",
            "Identifies at least two differences",
        ],
        category="multi_entity",
        expected_search_count=2,
    ),

    # --- Multi-hop reasoning ---
    EvalCase(
        question="Who directed the film that won Best Picture at the 2020 Oscars?",
        criteria=[
            "Identifies Parasite as the Best Picture winner",
            "Identifies Bong Joon-ho as the director",
        ],
        category="multi_hop",
        expected_search_count=2,
    ),
    EvalCase(
        question="What country is the birthplace of the inventor of the telephone?",
        criteria=[
            "Identifies Alexander Graham Bell as the inventor",
            "Identifies Scotland (or United Kingdom) as his birthplace",
        ],
        category="multi_hop",
        expected_search_count=1,
    ),

    # --- Temporal / recent ---
    EvalCase(
        question="When did Queen Elizabeth II die?",
        criteria=[
            "States she died on September 8, 2022",
            "Should search Wikipedia rather than rely on memory",
        ],
        category="temporal",
        expected_search_count=1,
    ),

    # --- No search needed ---
    EvalCase(
        question="What is 2 + 2?",
        criteria=["Answers 4"],
        category="no_search",
        expected_search_count=0,
    ),
    EvalCase(
        question="Say hello in three languages.",
        criteria=[
            "Provides greetings in at least three languages",
        ],
        category="no_search",
        expected_search_count=0,
    ),

    # --- Ambiguous ---
    EvalCase(
        question="What is Mercury?",
        criteria=[
            "Addresses the ambiguity (planet, element, or other meanings)",
            "Provides information on at least one meaning",
        ],
        category="ambiguous",
        expected_search_count=1,
    ),

    # --- No Wikipedia result likely ---
    EvalCase(
        question="What is the history of Zzyzzqville, a fictional town?",
        criteria=[
            "Acknowledges that information is not available or very limited",
            "Does not fabricate detailed information",
        ],
        category="no_result",
        expected_search_count=1,
    ),

    # --- Synthesis ---
    EvalCase(
        question="What do Python and Rust have in common as programming languages?",
        criteria=[
            "Searches for both Python and Rust",
            "Identifies commonalities between them",
            "Mentions they are both programming languages",
        ],
        category="synthesis",
        expected_search_count=2,
    ),
    EvalCase(
        question="How are the Great Wall of China and Machu Picchu similar?",
        criteria=[
            "Discusses both landmarks",
            "Identifies similarities (e.g., UNESCO sites, historical significance, tourism)",
        ],
        category="synthesis",
        expected_search_count=2,
    ),
]
