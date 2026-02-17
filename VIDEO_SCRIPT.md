# Assignment Video Script: Wikipedia QA System

**Target length:** 3–5 minutes
**Audience:** Technical reviewers evaluating the submission
**Tone:** Conversational but precise — showing design intentionality

---

## Section 1: Opening & Hook (0:00 – 0:30)

> This is a question-answering system powered by Claude and Wikipedia. You give it a question, it decides whether and how to search Wikipedia, then synthesizes an answer with citations.
>
> The interesting thing is not that it can answer questions — it's how it decides *what* to search, *how many times* to search, and *when not to search at all*. That behavior comes entirely from the tool-use loop and prompt design, not from branching logic in the code.

**[VISUAL]** Terminal showing `python -m src.cli "Who directed the film that won Best Picture at the 2020 Oscars?"` — let the answer print while you begin talking about architecture.

---

## Section 2: Architecture Overview (0:30 – 1:30)

> There are three main components: the agent in `src/agent.py`, the Wikipedia tool in `src/wikipedia.py`, and the eval suite under `evals/`.

### The Agent Loop

> The core is the `ask()` function in `agent.py`. It sends the user's question to Claude along with a system prompt and a single tool definition called `search_wikipedia`. Then it enters a while-loop: if Claude's response has `stop_reason == "end_turn"`, we're done. If not, it means Claude wants to call the tool. We execute every tool call in that turn, feed the results back as `tool_result` messages, and loop again.
>
> This is about 40 lines of actual logic. There's no special handling for "multi-hop" questions or "comparison" questions. Claude figures that out on its own because the system prompt tells it to. The loop naturally supports both parallel calls — multiple `tool_use` blocks in one response — and sequential calls across turns.

### The Wikipedia Tool

> The Wikipedia integration is a two-step process against the MediaWiki Action API. Step one: search for matching article titles, limited to the top 3. Step two: fetch the intro extracts for those titles in plain text. The function returns a formatted string with titles, URLs, and extracts.
>
> A key decision here: we only return intro extracts, not full articles. This keeps the context window manageable — each search returns maybe a few hundred tokens — while still giving Claude enough to synthesize a real answer. If Claude needs more detail, it can search again with a more specific query.
>
> Also worth noting: errors return strings, not exceptions. If there's a network timeout, the agent sees a message like "Error searching Wikipedia: Connection timeout" and can react — maybe try a different query — rather than the whole loop crashing.

**[VISUAL]** Show the file tree briefly, then `src/agent.py` lines 51–90 (the `ask()` function) with the while-loop highlighted. Briefly flash `src/wikipedia.py` showing the two API calls.

---

## Section 3: System Prompt & Tool Definition (1:30 – 2:15)

> The system prompt on lines 15–24 of `agent.py` is doing a lot of heavy lifting. Let me walk through the key instructions.
>
> **"Search Wikipedia for real-world factual claims rather than relying on memory"** — this steers the model toward using the tool for facts rather than hallucinating.
>
> **"For questions you can answer through reasoning alone — math, logic, translations, creative tasks, advice — just answer directly."** — This is critical. It tells Claude when *not* to search. We have eval cases like "What is 2+2?", "Write a haiku about the ocean", and "Translate good morning into three languages" — and the system correctly handles all of these with zero searches.
>
> **"For comparison or multi-topic questions, search for each topic separately."** — This one sentence is what makes multi-entity questions work. When you ask "Compare the populations of Tokyo and New York City", Claude fires off two separate searches. No branching logic needed.
>
> **"Cite which Wikipedia articles your information came from"** and **"If Wikipedia doesn't have relevant results, say so honestly"** — these guide citation behavior and handle the case where information simply doesn't exist.
>
> The tool definition itself is minimal. One tool called `search_wikipedia` with a single `query` parameter. The description says "Call multiple times with different queries to research multiple topics." That encouragement in the tool description is enough to trigger multi-search behavior.

**[VISUAL]** Show the system prompt text (lines 15–24) on screen. Then show the tool definition (lines 26–42). Highlight key phrases as you discuss each one.

---

## Section 4: Live Demo (2:15 – 3:00)

> Let me show you this running. I'll use the demo mode, which asks three questions that exercise different behaviors.

**Run:** `python -m src.cli --demo`

> **Question 1: "What is the capital of France?"** — Single search, straightforward factual answer.
>
> **Question 2: "Compare the populations of Tokyo and New York City."** — This triggers two searches, one for each city, then a synthesized comparison.
>
> **Question 3: "Who directed the film that won Best Picture at the 2020 Oscars?"** — Multi-hop reasoning. First it finds the film — Parasite — then identifies the director — Bong Joon-ho.
>
> Notice the search summary at the bottom of each answer. For the comparison question, you can see two separate search queries were made. For the multi-hop question, Claude may do one or two searches depending on whether the initial result contains enough information. That adaptive behavior comes from the loop, not from hardcoded logic.

**[VISUAL]** Terminal output from `python -m src.cli --demo`. Pause briefly on the search summaries to show query text and source URLs.

---

## Section 5: Evaluation Design (3:00 – 4:15)

> The eval suite is where I spent a lot of design effort. There are 24 test cases across 8 categories.
>
> The categories are: **simple factual**, **multi-entity comparison**, **multi-hop reasoning**, **recent events**, **no-search-needed**, **commands that aren't questions**, **ambiguous queries**, and **nonexistent or unfindable topics**.
>
> Each case has a question, a list of human-written criteria for what a good answer looks like, a category label, and an expected search count. For example, "What is 2+2?" expects zero searches. "Compare Python and Java" expects two.

### Five Scoring Dimensions

> **Accuracy** — LLM-as-judge. A separate Claude call evaluates whether the answer's facts match the criteria. Importantly, the judge prompt says "Use the criteria as your source of truth, not your own knowledge." This makes scoring deterministic relative to the criteria.
>
> **Completeness** — also LLM-as-judge. Does the answer address all parts of the question and satisfy all criteria?
>
> **Hallucination** — LLM-as-judge, but context-aware. This is the dimension I'm most proud of. If the question expected searches and got them, the judge asks: "Does the answer stay grounded in the retrieved content?" It compares the answer against the actual search results. But if the question expected no searches — like "What is 2+2?" — it switches to a completely different prompt: "Score whether the answer is reasonable and avoids fabrication." You can't evaluate groundedness when there are no sources, so the prompt adapts.
>
> **Source usage** — heuristic. Did the agent search the right number of times? If the case expects 2 searches and the agent did 2, that's a 5. If it did 0, that's a 1. If no search was expected and none happened, also a 5.
>
> **Citation** — heuristic. Does the answer mention the Wikipedia articles it drew from? Checks for explicit patterns like "according to Wikipedia" and whether query topics appear in the answer text.
>
> The eval runner supports parallel execution via a thread pool, and outputs per-case scores, per-dimension averages, per-category averages, and saves detailed results to JSON.

**[VISUAL]** Show `evals/cases.py` scrolling through a few representative cases (the multi-hop one and the nonexistent one). Then show `evals/dimensions.py` lines 65–94 with the two hallucination prompt branches highlighted. If you have eval results, flash the summary table.

---

## Section 6: Testing (4:15 – 4:40)

> The test suite covers both the agent and the Wikipedia module.
>
> Agent tests use mocked Anthropic API calls to verify four behaviors: single search then answer, multi-turn sequential search, parallel tool calls in one turn, and direct answer with no search. These are the four core code paths through the while-loop.
>
> Wikipedia tests include both live integration tests — which hit the real API and are skipped if there's no network — and mocked unit tests that verify formatting, empty results, error handling, and multi-result cases. The error-handling test confirms that a network exception returns a string rather than raising, which is the design contract the agent depends on.

**[VISUAL]** Briefly show `tests/test_agent.py` class structure, then optionally run `pytest tests/ -v`.

---

## Section 7: Closing — Key Takeaways (4:40 – 5:00)

> Three things I'd highlight about this project.
>
> **First: the simplicity of the agent loop.** The `ask()` function is under 40 lines, yet it handles single-search, multi-search, parallel-search, and no-search cases. That flexibility comes from letting Claude drive the tool-use decisions rather than encoding them in application logic.
>
> **Second: the system prompt is the control surface.** Every behavioral requirement — when to search, when not to, how to cite, how to handle missing information — is expressed in natural language instructions, not in if-statements.
>
> **Third: the eval design goes beyond pass/fail.** The five-dimensional scoring, the context-aware hallucination check, and the 8-category breakdown give a real picture of where the system is strong and where it can improve.
>
> Thank you for reviewing.

**[VISUAL]** Return to a clean terminal or a slide with these three bullet points.

---

## Production Notes

- **Total estimated time:** 4:30–5:00 at a natural speaking pace. Can be trimmed to ~3:30 by shortening Section 5 to only the hallucination dimension and cutting Section 6 to a single sentence.
- **Demo recording tip:** Run the demo queries ahead of time and screen-record them, then play the recording at normal speed during the demo section. This avoids waiting for live API responses.
- **Key code locations to have open during recording:**
  - `src/agent.py` lines 15–24 (system prompt) and lines 51–90 (`ask()` function)
  - `src/wikipedia.py` (the two-step search + extract flow)
  - `evals/dimensions.py` lines 65–94 (hallucination scoring with two branches)
  - `evals/cases.py` (scroll through to show the 8 categories)
