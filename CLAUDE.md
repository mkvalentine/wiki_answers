# CLAUDE.md

## What This Is

Question-answering system using Claude + Wikipedia. Prompt engineering take-home assignment.

## Commands

```bash
python -m src.cli "question"       # Ask a question
python -m src.cli --demo           # Run demo queries
python -m evals.run_evals          # Run eval suite
pytest tests/                      # Run tests
```

## Setup

```bash
python3 -m venv venv && source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env               # Add ANTHROPIC_API_KEY
```

## Architecture

```
src/agent.py        # System prompt, tool definition, tool-use loop
src/wikipedia.py    # search_wikipedia(query) via MediaWiki API
src/cli.py          # CLI entry point
evals/cases.py      # Eval test cases
evals/dimensions.py # Scoring dimensions (accuracy, completeness, source usage, hallucination, citation)
evals/run_evals.py  # Eval runner — outputs summary table + results.json
tests/              # pytest unit tests
```

## Key Design Decisions

- **Multi-query is handled by the tool loop, not special logic.** The `ask()` function loops until `stop_reason == "end_turn"`. Claude can make parallel tool calls (multiple in one turn) or sequential calls (across turns). The system prompt encourages searching multiple topics separately.
- **Wikipedia tool returns intro extracts** from top 3 matching articles. Short enough to fit context, detailed enough to be useful. If Claude needs more, it searches again with a refined query.
- **Evals use LLM-as-judge** (separate Claude call) for subjective dimensions (accuracy, completeness, hallucination) and **heuristic checks** for mechanical ones (source usage, citation).
- **Model:** `claude-sonnet-4-20250514` (configurable via env var).

## Constraints

- Must use Anthropic API — no built-in `web_search` tool type
- Wikipedia integration is custom (MediaWiki Action API)
- Focus on prompt quality and eval design over infrastructure
