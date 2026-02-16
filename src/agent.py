"""Agent that answers questions using Claude + Wikipedia tool loop."""

import os
from dataclasses import dataclass, field

import anthropic
from dotenv import load_dotenv

from src.wikipedia import search_wikipedia

load_dotenv()

MODEL = os.getenv("ANTHROPIC_MODEL", "claude-sonnet-4-20250514")

SYSTEM_PROMPT = """You answer questions using Wikipedia as your primary knowledge source.

Guidelines:
- Search Wikipedia for real-world factual claims rather than relying on memory
- For questions you can answer through reasoning alone — math, logic, translations, creative tasks, advice — just answer directly
- For comparison or multi-topic questions, search for each topic separately
- Synthesize information from multiple searches into a coherent answer
- Cite which Wikipedia articles your information came from
- If Wikipedia doesn't have relevant results, say so honestly
- Be concise but thorough in a neutral, reporting tone ("According to Wikipedia," not "Based on the articles I found")"""

TOOL = {
    "name": "search_wikipedia",
    "description": (
        "Search Wikipedia and return extracts from matching articles. "
        "Call multiple times with different queries to research multiple topics."
    ),
    "input_schema": {
        "type": "object",
        "properties": {
            "query": {
                "type": "string",
                "description": "Search query",
            }
        },
        "required": ["query"],
    },
}


@dataclass
class AgentResponse:
    answer: str
    searches: list[dict] = field(default_factory=list)


def ask(question: str) -> AgentResponse:
    """Ask a question and get an answer using Claude + Wikipedia.

    Runs a tool-use loop: Claude can call search_wikipedia zero or more times,
    then produces a final text answer.
    """
    client = anthropic.Anthropic()
    messages = [{"role": "user", "content": question}]
    searches = []

    while True:
        response = client.messages.create(
            model=MODEL,
            system=SYSTEM_PROMPT,
            tools=[TOOL],
            messages=messages,
            max_tokens=4096,
        )

        messages.append({"role": "assistant", "content": response.content})

        if response.stop_reason == "end_turn":
            break

        # Execute all tool calls in this turn
        tool_results = []
        for block in response.content:
            if block.type == "tool_use":
                result = search_wikipedia(block.input["query"])
                searches.append({"query": block.input["query"], "result": result})
                tool_results.append({
                    "type": "tool_result",
                    "tool_use_id": block.id,
                    "content": result,
                })

        messages.append({"role": "user", "content": tool_results})

    answer = "".join(b.text for b in response.content if hasattr(b, "text"))
    return AgentResponse(answer=answer, searches=searches)
