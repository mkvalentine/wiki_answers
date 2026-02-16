"""CLI entry point for the Wikipedia QA system."""

import argparse
import sys

from dotenv import load_dotenv

from src.agent import ask


DEMO_QUESTIONS = [
    "What is the capital of France?",
    "Compare the populations of Tokyo and New York City.",
    "Who directed the film that won Best Picture at the 2020 Oscars?",
    "What is 2 + 2?",
]


def print_response(question: str, response) -> None:
    """Print a formatted question/answer with search summary."""
    print(f"\n{'=' * 60}")
    print(f"Q: {question}")
    print(f"{'=' * 60}")
    print(f"\n{response.answer}\n")
    if response.searches:
        print(f"--- Searches ({len(response.searches)}) ---")
        for s in response.searches:
            lines = s["result"].split("\n")
            sources = [
                f"{t}: {u}"
                for t, u in zip(
                    [l.removeprefix("## ") for l in lines if l.startswith("## ")],
                    [l.removeprefix("URL: ") for l in lines if l.startswith("URL: ")],
                )
            ]
            print(f"  • \"{s['query']}\"")
            for src in sources:
                print(f"    → {src}")
    else:
        print("--- No searches performed ---")
    print()


def main() -> None:
    load_dotenv()

    parser = argparse.ArgumentParser(description="Ask questions using Claude + Wikipedia")
    parser.add_argument("question", nargs="?", help="Question to ask")
    parser.add_argument("--demo", action="store_true", help="Run demo queries")
    args = parser.parse_args()

    if args.demo:
        for q in DEMO_QUESTIONS:
            response = ask(q)
            print_response(q, response)
        return

    if not args.question:
        parser.print_help()
        sys.exit(1)

    response = ask(args.question)
    print_response(args.question, response)


if __name__ == "__main__":
    main()
