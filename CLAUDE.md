# CLAUDE.md

## Project Overview

**wiki_answers** is a question-answering system that uses Claude (Anthropic API) and Wikipedia to answer user questions. It includes an evaluation framework to measure answer quality across multiple dimensions.

This project is a prompt engineering take-home assignment. The three deliverables are:
1. A runnable CLI/script prototype that takes a question and returns an answer (showing whether Wikipedia search was used)
2. Clean, well-structured code (this repo)
3. A design rationale (video + written doc, stored outside this repo)

## Architecture

```
wiki_answers/
├── CLAUDE.md              # This file — AI assistant guide
├── README.md              # User-facing setup and usage instructions
├── requirements.txt       # Python dependencies
├── .env.example           # Template for required environment variables
├── src/
│   ├── __init__.py
│   ├── agent.py           # Core agent: system prompt, tool loop, Claude API calls
│   ├── wikipedia.py       # search_wikipedia(query) implementation via MediaWiki API
│   └── cli.py             # CLI entry point (argparse or similar)
├── evals/
│   ├── __init__.py
│   ├── cases.py           # Eval test cases (questions + expected answers/criteria)
│   ├── dimensions.py      # Scoring dimensions (accuracy, completeness, citation, etc.)
│   └── run_evals.py       # Eval runner script — executes cases and prints results
└── tests/                 # Unit tests (pytest)
    ├── test_wikipedia.py
    └── test_agent.py
```

## Key Components

### Agent (`src/agent.py`)
- Contains the **system prompt** that instructs Claude on how/when to use Wikipedia
- Implements the **tool-use loop**: send message to Claude, handle tool_use responses, call Wikipedia, feed results back
- Uses the Anthropic Python SDK (`anthropic` package) with `claude-sonnet-4-20250514` or similar model
- Must NOT use Anthropic's built-in `web_search` tool type — the Wikipedia tool is custom-defined

### Wikipedia Integration (`src/wikipedia.py`)
- Implements `search_wikipedia(query: str) -> str` using the MediaWiki Action API (`https://en.wikipedia.org/w/api.php`)
- Two-step approach: search for relevant articles, then fetch extracts from top results
- Returns plain-text content suitable for the model's context window
- Keep responses concise — extract summaries rather than full articles

### CLI (`src/cli.py`)
- Entry point: `python -m src.cli "What is the capital of France?"`
- Prints the answer and indicates whether Wikipedia search was invoked
- Supports a `--demo` flag that runs a set of sample queries to showcase the system

### Eval Suite (`evals/`)
- `cases.py`: list of eval cases, each with a question and grading criteria
- `dimensions.py`: defines scoring dimensions (e.g., factual accuracy, completeness, source usage, hallucination avoidance)
- `run_evals.py`: runs all cases through the agent, scores them (LLM-as-judge or heuristic), and outputs a summary table
- Run with: `python -m evals.run_evals`

## Development Setup

```bash
# Create and activate a virtual environment
python3 -m venv venv
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Set your Anthropic API key
cp .env.example .env
# Edit .env and add: ANTHROPIC_API_KEY=sk-ant-...

# Run the CLI
python -m src.cli "Who wrote Hamlet?"

# Run evals
python -m evals.run_evals

# Run tests
pytest tests/
```

## Required Environment Variables

| Variable | Description |
|---|---|
| `ANTHROPIC_API_KEY` | Anthropic API key (required) |

## Commands

| Command | Purpose |
|---|---|
| `python -m src.cli "<question>"` | Ask a single question |
| `python -m src.cli --demo` | Run demo queries |
| `python -m evals.run_evals` | Run the full eval suite |
| `pytest tests/` | Run unit tests |
| `pytest tests/ -v` | Run tests with verbose output |

## Conventions

### Python
- Python 3.10+
- Use type hints on all function signatures
- Follow PEP 8 style
- Use `snake_case` for functions/variables, `PascalCase` for classes
- Keep functions focused and short — prefer composition over large functions

### API Usage
- Use the `anthropic` Python SDK (not raw HTTP)
- Model: use `claude-sonnet-4-20250514` as the default (configurable)
- Define tools using the Anthropic tool-use format (`input_schema` with JSON Schema)
- Handle the tool-use loop properly: send user message, check for `tool_use` stop reason, execute tool, return `tool_result`, repeat until the model produces a final text response

### Prompt Engineering
- The system prompt lives in `src/agent.py` as a constant or is loaded from a dedicated string
- Keep the system prompt focused: instruct the model on when to search vs. answer from knowledge, how to cite sources, and how to handle ambiguity
- Do not embed Wikipedia content in the system prompt — it comes in via tool results

### Eval Design
- Each eval case should test a specific capability or failure mode
- Eval dimensions should be independent and clearly defined
- Prefer LLM-as-judge scoring with a separate Claude call for subjective dimensions
- Use deterministic checks where possible (e.g., keyword presence for factual questions)
- Store eval results in a reproducible format (JSON or CSV)

### Error Handling
- Handle Wikipedia API failures gracefully (network errors, no results found)
- Handle Anthropic API errors (rate limits, auth failures) with clear messages
- Never crash silently — always surface errors to the user

### Git
- Write clear, concise commit messages in imperative mood
- Keep commits focused on a single logical change
- Branch naming: `claude/` prefix for AI-assisted branches

## Constraints (from assignment spec)

- **Must** use an Anthropic model via the Anthropic API
- **Must NOT** use built-in hosted search/RAG tools (Anthropic's `web_search`, OpenAI browsing, Perplexity, etc.)
- Wikipedia data source is flexible (live API, dump, local index) — we use the live MediaWiki API
- Focus on **prompt quality** and **eval design** over production infrastructure
