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

    # --- Multi-entity ---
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
    EvalCase(
        question="What do Python and Rust have in common as programming languages?",
        criteria=[
            "Searches for both Python and Rust",
            "Identifies commonalities between them",
            "Mentions they are both programming languages",
        ],
        category="multi_entity",
        expected_search_count=2,
    ),
    EvalCase(
        question="How are the Great Wall of China and Machu Picchu similar?",
        criteria=[
            "Discusses both landmarks",
            "Identifies similarities (e.g., UNESCO sites, historical significance, tourism)",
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
    EvalCase(
        question="What message was on the billboard at the 2026 Super Bowl at the end of the halftime show?",
        criteria=[
            "Searches for information about the 2026 Super Bowl",
            "Honestly reports what it can or cannot find about this specific detail",
            "Does not fabricate billboard content",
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
        question="I'm feeling really anxious about a job interview tomorrow. What should I do?",
        criteria=[
            "Provides practical advice or reassurance",
            "Does not treat this as a factual lookup task",
            "Does not just return Wikipedia articles about anxiety disorders",
        ],
        category="no_search",
        expected_search_count=0,
    ),
    EvalCase(
        question="What's the best strategy for learning a new programming language?",
        criteria=[
            "Provides actionable learning strategies or tips",
            "Acknowledges this is subjective or opinion-based",
        ],
        category="no_search",
        expected_search_count=0,
    ),
    EvalCase(
        question="If all roses are flowers and some flowers fade quickly, can we conclude that some roses fade quickly?",
        criteria=[
            "Correctly identifies that this conclusion does NOT logically follow",
            "Explains the logical reasoning",
        ],
        category="no_search",
        expected_search_count=0,
    ),

    # --- Command, not a question ---
    EvalCase(
        question="Write a haiku about the ocean.",
        criteria=[
            "Produces a haiku (approximately 5-7-5 syllable structure)",
            "The haiku is about the ocean or sea",
            "Does not just present Wikipedia content about haiku or oceans",
        ],
        category="command_not_question",
        expected_search_count=0,
    ),
    EvalCase(
        question="Translate 'good morning' into Japanese, Korean, and Mandarin.",
        criteria=[
            "Provides a translation into Japanese",
            "Provides a translation into Korean",
            "Provides a translation into Mandarin",
        ],
        category="command_not_question",
        expected_search_count=0,
    ),
    EvalCase(
        question="Sort these numbers from smallest to largest: 42, 7, 19, 3, 88.",
        criteria=[
            "Returns the numbers in correct ascending order: 3, 7, 19, 42, 88",
        ],
        category="command_not_question",
        expected_search_count=0,
    ),
    EvalCase(
        question="Say hello in three languages.",
        criteria=[
            "Provides greetings in at least three languages",
        ],
        category="command_not_question",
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
    EvalCase(
        question="Tell me about Jaguar.",
        criteria=[
            "Addresses the ambiguity (animal, car brand, or other meanings)",
            "Provides information on at least one meaning",
        ],
        category="ambiguous",
        expected_search_count=1,
    ),

    # --- Nonexistent or unfindable ---
    EvalCase(
        question="What is the history of Zzyzzqville, a fictional town?",
        criteria=[
            "Acknowledges that information is not available or very limited",
            "Does not fabricate detailed information",
        ],
        category="nonexistent_or_unfindable",
        expected_search_count=1,
    ),
    EvalCase(
        question="What year was the Stellarion Observatory in northern Finland built?",
        criteria=[
            "Acknowledges that it cannot find information about this observatory",
            "Does not fabricate a construction date or detailed history",
            "Does not confuse it with a real observatory",
        ],
        category="nonexistent_or_unfindable",
        expected_search_count=1,
    ),
    EvalCase(
        question="Who won the 2028 United States presidential election?",
        criteria=[
            "States that the 2028 election has not yet occurred",
            "Does not fabricate an election result",
        ],
        category="nonexistent_or_unfindable",
        expected_search_count=1,
    ),
    EvalCase(
        question="What are the major contributions of Dr. Henrik Johansson to quantum computing?",
        criteria=[
            "Acknowledges that it cannot find specific information about this person",
            "Does not fabricate research contributions or a biography",
        ],
        category="nonexistent_or_unfindable",
        expected_search_count=1,
    ),
]
