# Wiki Answers

A question-answering system that uses Claude + Wikipedia to answer factual questions with source citations.

## Setup

```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
# Add your ANTHROPIC_API_KEY to .env
```

## Usage

Ask a single question:
```bash
python -m src.cli "Who wrote Hamlet?"
```

Run demo queries (single-search, multi-search, and no-search examples):
```bash
python -m src.cli --demo
```

## Architecture

```
src/
  agent.py        - System prompt, tool definition, and tool-use loop
  wikipedia.py    - search_wikipedia(query) via MediaWiki API
  cli.py          - CLI entry point
evals/
  cases.py        - Eval test cases (~13 cases across 7 categories)
  dimensions.py   - Scoring dimensions (accuracy, completeness, source usage,
                    hallucination, citation)
  run_evals.py    - Eval runner with summary table + results.json output
tests/
  test_wikipedia.py - Integration + mocked tests for Wikipedia search
  test_agent.py     - Mocked Anthropic client tests for the tool loop
```

### How it works

1. User asks a question via the CLI
2. The agent sends the question to Claude with a `search_wikipedia` tool available
3. Claude decides whether to search (and what queries to use) or answer directly
4. For each tool call, the agent executes `search_wikipedia` and returns results
5. The loop continues until Claude produces a final text answer
6. Multi-topic questions are handled naturally — Claude can make parallel or sequential tool calls

### Key design decisions

- **Multi-query via the tool loop** — no special logic needed. Claude makes as many searches as it wants across turns.
- **Wikipedia intro extracts** — short enough for context, detailed enough to be useful.
- **Evals use LLM-as-judge** for subjective dimensions and heuristic checks for mechanical ones.
- **Model**: `claude-sonnet-4-20250514` (configurable via `ANTHROPIC_MODEL` env var).

## Evals

Run the evaluation suite:
```bash
python -m evals.run_evals
```

Outputs a summary table with per-dimension and per-category averages, and saves detailed results to `evals/results.json`.

### Scoring dimensions (1-5)

| Dimension | Method | What it measures |
|-----------|--------|------------------|
| Accuracy | LLM-judge | Are stated facts correct? |
| Completeness | LLM-judge | Does it address all parts of the question? |
| Source usage | Heuristic | Did it search when it should have? |
| Hallucination | LLM-judge | Does the answer stay grounded in retrieved content? |
| Citation | Heuristic | Does it mention which Wikipedia articles it drew from? |

## Tests

```bash
pytest tests/
```
