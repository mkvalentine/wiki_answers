# Wiki Answers

Question-answering system that uses Claude + Wikipedia to answer factual questions with source citations.

## Quickstart

```bash
python3 -m venv venv && source venv/bin/activate
pip install -r requirements.txt
```

**Before running anything**, copy the env file and add your API key:

```bash
cp .env.example .env
```

Open `.env` and set your key:

```
ANTHROPIC_API_KEY=sk-ant-...
```

Try it:

```bash
python -m src.cli "Who wrote Hamlet?"
```

## Commands

| Command | What it does |
|---------|-------------|
| `python -m src.cli "Who invented the quantum computer?"` | Ask a single question |
| `python -m src.cli --demo` | Run 4 demo queries (simple, multi-search, multi-hop, no-search) |
| `python -m evals.run_evals` | Run the full 24-case eval suite |
| `EVAL_MAX_WORKERS=2 python -m evals.run_evals` | Run evals with parallel workers and stagger delay (see below) |
| `pytest tests/` | Run unit tests |

## How It Works

1. User asks a question via the CLI
2. The agent sends it to Claude with a `search_wikipedia` tool available
3. Claude decides whether to search (and what queries to use) or answer directly
4. For each tool call, the agent executes `search_wikipedia` and returns results
5. The loop continues until Claude produces a final text answer

Multi-topic questions are handled naturally — Claude can issue parallel tool calls (multiple in one turn) or sequential calls (across turns). No special multi-query logic needed.

## Architecture

```
src/
  agent.py          - System prompt, tool definition, and tool-use loop
  wikipedia.py      - search_wikipedia(query) via MediaWiki API
  cli.py            - CLI entry point
  __main__.py       - Enables `python -m src`

evals/
  cases.py          - 24 eval cases across 8 categories
  dimensions.py     - 5 scoring dimensions (LLM-judge + heuristic)
  run_evals.py      - Parallel eval runner → summary table + results.json
  __main__.py       - Enables `python -m evals`

tests/
  test_agent.py     - Mocked Anthropic client tests for the tool loop
  test_wikipedia.py - Integration + mocked tests for Wikipedia search
```

## Eval System

Run evals with `python -m evals.run_evals`. Outputs a per-case breakdown, dimension averages, category averages, and saves detailed results to `evals/results.json`.

To speed up evals with parallel workers, set `EVAL_MAX_WORKERS` and `EVAL_CASE_DELAY` (seconds between starting each case, to avoid rate limits):

```bash
EVAL_MAX_WORKERS=2 python -m evals.run_evals
```

If you have higher rate limits, you can increase the workers/decrease the delay:
```bash
EVAL_MAX_WORKERS=4 EVAL_CASE_DELAY=5 python -m evals.run_evals
```

| Variable | Default | Description |
|----------|---------|-------------|
| `EVAL_MAX_WORKERS` | `1` | Number of concurrent eval workers |
| `EVAL_CASE_DELAY` | `0` (1 worker) or `10` (2+ workers) | Seconds between submitting each case (set to `0` to disable) |

### Scoring dimensions (1–5 scale)

| Dimension | Method | What it measures |
|-----------|--------|------------------|
| Accuracy | LLM-judge | Are stated facts correct? |
| Completeness | LLM-judge | Does it address all parts of the question? |
| Hallucination | LLM-judge | Is the answer grounded in sources (or reasonable if no search was needed)? |
| Source usage | Heuristic | Did it search the right number of times? |
| Citation | Heuristic | Does it mention which Wikipedia articles it drew from? |

LLM-judge dimensions send the question, answer, and criteria to a separate Claude call that returns a 1–5 score. Heuristic dimensions inspect search counts and answer text directly.

The hallucination scorer uses two distinct prompts depending on whether the case involved searches: for cases that searched Wikipedia, it checks whether the answer stays grounded in the retrieved content; for cases where no search was expected (math, advice, logic, etc.), it checks whether the answer is reasonable and avoids fabrication.

### Eval categories

| Category | Cases | What it tests |
|----------|------:|---------------|
| simple_factual | 2 | Single-fact lookups |
| multi_entity | 4 | Compare or synthesize across two topics |
| multi_hop | 2 | Chained reasoning |
| temporal | 2 | Time-sensitive facts |
| no_search | 4 | Questions but no wikipedia search is needed (math, advice, logic, opinion) |
| command_not_question | 4 | Tasks, not questions & no wikipedia search is needed |
| ambiguous | 2 | Multiple meanings |
| nonexistent_or_unfindable | 4 | Fake or future people/events/places — should not hallucinate |

Each case specifies a question, grading criteria, category, and optionally an expected search count.

## Design Decisions

- **Multi-query via the tool loop** — no special logic. Claude makes as many searches as it wants across turns.
- **Wikipedia intro extracts** — top 3 matching articles, intro text only. Short enough for context, detailed enough to be useful.
- **Evals use LLM-as-judge** for subjective dimensions and heuristic checks for mechanical ones.
- **Model**: `claude-sonnet-4-20250514` (configurable via `ANTHROPIC_MODEL` env var).

## Tests

```bash
pytest tests/
```

Tests use mocked Anthropic clients to verify the tool loop logic (single search, multi-turn, parallel calls, direct answers). Wikipedia tests include both live integration tests and mocked tests for error handling.
