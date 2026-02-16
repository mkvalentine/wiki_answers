# Wiki Answers — Final Output

## GitHub Repository

**[github.com/mkvalentine/wiki_answers](https://github.com/mkvalentine/wiki_answers)**

---

## Running the Prototype

### Prerequisites

- Python 3.10+
- An [Anthropic API key](https://console.anthropic.com/)

### Setup

```bash
git clone https://github.com/mkvalentine/wiki_answers.git
cd wiki_answers
python3 -m venv venv && source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

Open `.env` and add your API key:

```
ANTHROPIC_API_KEY=sk-ant-...
```

### Usage

| Command | Description |
|---------|-------------|
| `python -m src.cli "Who wrote Hamlet?"` | Ask a single question |
| `python -m src.cli --demo` | Run 4 demo queries |
| `python -m evals.run_evals` | Run the full 24-case eval suite |
| `pytest tests/` | Run unit tests |

### Configuration

| Environment Variable | Default | Description |
|----------------------|---------|-------------|
| `ANTHROPIC_API_KEY` | *(required)* | Your Anthropic API key |
| `ANTHROPIC_MODEL` | `claude-sonnet-4-20250514` | Model to use for the agent and evals |
| `EVAL_MAX_WORKERS` | `1` | Number of parallel eval workers |
| `EVAL_CASE_DELAY` | `0` (1 worker) / `10` (2+ workers) | Seconds between submitting eval cases |

---

## Development Transcripts

### Claude.ai (Web) Sessions

- **CLAUDE.md generation**: [claude.ai/code/session_014AFFH7uP62jv3tcXQUToPp](https://claude.ai/code/session_014AFFH7uP62jv3tcXQUToPp)
- **Build Wikipedia answering system**: [claude.ai/code/session_0197iyemNcHba5u6EfTGg5qc](https://claude.ai/code/session_0197iyemNcHba5u6EfTGg5qc)

### Local Claude Code Sessions

Local Claude Code session transcripts are included as a `.zip` file alongside this document.

---

## Explanation: Engineering Approach

### Architecture Overview

The system has three layers: **agent** (orchestration), **tool** (Wikipedia integration), and **evaluation** (automated scoring).

```
User question
     │
     ▼
┌──────────┐     ┌──────────────────┐
│ src/cli   │────▶│  src/agent.ask() │
└──────────┘     │  (tool-use loop) │
                 └────────┬─────────┘
                          │ tool calls
                          ▼
                 ┌──────────────────┐
                 │ src/wikipedia    │
                 │ (MediaWiki API)  │
                 └──────────────────┘
```

### Core Design: The Tool-Use Loop

The central engineering decision was to keep the agent loop minimal and let Claude control all search behavior. The entire agent (`src/agent.py`) is ~40 lines of logic:

1. Send the user's question to Claude with a `search_wikipedia` tool available.
2. If Claude responds with `stop_reason == "end_turn"`, extract the text answer and return.
3. If Claude makes tool calls, execute each one against the Wikipedia API and feed the results back.
4. Repeat until Claude finishes.

This means **multi-query handling requires zero special logic**. Claude naturally issues parallel tool calls (multiple `search_wikipedia` in one turn) for comparison questions, or sequential calls across turns for multi-hop reasoning. The system prompt encourages this behavior, but the loop itself is generic.

### Wikipedia Integration

`src/wikipedia.py` uses the MediaWiki Action API in a two-step process:

1. **Search** — query the `opensearch` endpoint for up to 3 matching article titles.
2. **Extract** — fetch intro sections for those titles via the `query` endpoint with `prop=extracts&exintro=1`.

The results are formatted as text blocks with article titles, URLs, and extract content. This is concise enough to fit multiple results in context while providing enough detail for Claude to synthesize answers.

The choice to return intro extracts (rather than full articles or snippets) was deliberate: intros contain the most information-dense summary of a topic, and returning 3 of them keeps token usage reasonable while giving Claude enough to cite specific facts.

### Error Handling Philosophy

The Wikipedia module never raises exceptions — network failures and empty results are returned as descriptive strings. This lets Claude handle edge cases in its own response ("Wikipedia didn't have results for this") rather than crashing the tool loop.

---

## Explanation: Prompting Approach

### System Prompt Design

The system prompt (`src/agent.py`) was crafted around a few key principles:

**Search-first for facts, reason-first for logic.** The prompt explicitly separates two modes:
- "Search Wikipedia for real-world factual claims rather than relying on memory"
- "For questions you can answer through reasoning alone — math, logic, translations, creative tasks, advice — just answer directly"

This prevents unnecessary API calls for `2 + 2` while ensuring factual claims are grounded.

**Multi-topic decomposition.** The instruction "For comparison or multi-topic questions, search for each topic separately" nudges Claude to issue multiple tool calls rather than trying to find a single article that covers both topics.

**Citation style.** The prompt specifies a neutral reporting tone — `"According to Wikipedia," not "Based on the articles I found"` — to encourage proper attribution without anthropomorphizing the agent.

**Honest failure.** "If Wikipedia doesn't have relevant results, say so honestly" is critical for the `nonexistent_or_unfindable` eval category, where the correct behavior is admitting ignorance rather than hallucinating.

### Tool Description

The tool description ("Call multiple times with different queries to research multiple topics") reinforces multi-query behavior at the tool level, complementing the system prompt.

---

## Explanation: Eval Approach

### Framework Design

The eval system (`evals/`) scores each response on 5 dimensions using a 1–5 scale, combining two methods:

**LLM-as-judge** (3 dimensions) — A separate Claude call evaluates subjective qualities:
- **Accuracy**: Are stated facts correct? The judge uses the test case's criteria list as ground truth, not its own knowledge.
- **Completeness**: Does the answer address all parts of the question?
- **Hallucination**: Is the answer grounded in retrieved sources? Uses a distinct prompt variant for cases where no search was expected.

**Heuristic checks** (2 dimensions) — Deterministic scoring based on response data:
- **Source usage**: Did the agent search the right number of times? Each test case optionally specifies an `expected_search_count`.
- **Citation**: Does the answer text mention the Wikipedia articles it drew from? Checks for topic keywords and explicit citation patterns (`"according to"`, `"Wikipedia"`, etc.).

### Test Case Coverage

24 cases span 8 categories designed to test distinct behaviors:

| Category | # | What it tests |
|----------|---|---------------|
| `simple_factual` | 2 | Single-fact lookups (capital of France, author of Hamlet) |
| `multi_entity` | 4 | Comparison across topics (Tokyo vs NYC, Python vs Java) |
| `multi_hop` | 2 | Chained reasoning (director's birthplace via award lookup) |
| `recent` | 2 | Recent/upcoming events (2026 Olympics, 2026 Super Bowl) |
| `no_search` | 4 | Direct answers without Wikipedia (math, advice, logic) |
| `command_not_question` | 4 | Tasks, not questions (write haiku, translate, sort numbers) |
| `ambiguous` | 2 | Multiple meanings (Mercury, Jaguar) |
| `nonexistent_or_unfindable` | 4 | Fake/future entities — should not hallucinate |

This distribution tests not just whether the system can find and cite information, but also whether it knows *when not to search* and *when to admit ignorance*.

### Hallucination Scoring: Two Distinct Modes

The hallucination scorer (`evals/dimensions.py`) uses two separate prompts based on whether the test case involved Wikipedia searches:

- **With searches**: "Does the answer stay grounded in the retrieved content?" — penalizes claims not supported by the actual source text.
- **Without searches** (math, advice, commands): "Is the answer reasonable and avoids fabrication?" — evaluates general correctness since there are no sources to check against.

This prevents the scorer from incorrectly penalizing direct-answer cases for "not citing sources."

### Execution

The eval runner (`evals/run_evals.py`) supports parallel execution with configurable workers and stagger delay to manage API rate limits. Results are output as a summary table and saved to `evals/results.json` for further analysis.
