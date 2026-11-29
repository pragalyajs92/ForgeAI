
import argparse
import json
import sys
from pathlib import Path

from backend.app.runner.agent_executor import AgentExecutor


PROJECT_ROOT = Path(__file__).resolve().parents[3]

DEFAULT_SPEC_PATH = PROJECT_ROOT / "artifacts" / "agent_spec.json"


def load_agent_spec(spec_path: str) -> dict:
    """
    Load and validate a generated agent specification.
    """

    path = Path(spec_path)

    if not path.is_absolute():
        path = PROJECT_ROOT / path

    if not path.exists():
        raise FileNotFoundError(
            f"Agent specification not found: {path}"
        )

    if path.suffix.lower() != ".json":
        raise ValueError(
            "Agent specification must be a JSON file."
        )

    try:
        with path.open("r", encoding="utf-8") as file:
            agent_spec = json.load(file)

    except json.JSONDecodeError as error:
        raise ValueError(
            f"Invalid JSON in agent specification: {error}"
        )

    if not isinstance(agent_spec, dict):
        raise ValueError(
            "Agent specification must contain a JSON object."
        )

    required_fields = [
        "agent_name",
        "objective",
        "system_prompt",
        "retrieval_config",
        "output_contract",
        "constraints",
        "source_documents",
    ]

    missing_fields = [
        field
        for field in required_fields
        if field not in agent_spec
    ]

    if missing_fields:
        raise ValueError(
            f"Agent specification is missing fields: {missing_fields}"
        )

    print(f"Loaded specification: {path}")

    return agent_spec


def display_response(result: dict):
    """
    Display the generated answer and its source information.
    """

    print("\n" + "=" * 65)
    print("AGENT RESPONSE")
    print("=" * 65)

    print(result.get("output", "No response generated."))

    print("\n" + "-" * 65)
    print("EXECUTION DETAILS")
    print("-" * 65)

    print(f"Agent: {result.get('agent_name')}")
    print(f"Status: {result.get('status')}")
    print(f"Grounding status: {result.get('grounding_status')}")

    sources = result.get("sources", [])

    if sources:
        print("\nSources:")

        for source in sources:
            print(f"- {source}")
    else:
        print("\nSources: No documents retrieved.")

    if result.get("retrieval_empty"):
        print(
            "\nWarning: No relevant information was retrieved "
            "from the assigned documents."
        )

    print("=" * 65)


def start_chat(spec_path: str):
    """
    Start an interactive chat session for any generated agent.
    """

    try:
        agent_spec = load_agent_spec(spec_path)

    except (FileNotFoundError, ValueError) as error:
        print(f"\nConfiguration error: {error}")
        return

    executor = AgentExecutor()

    agent_name = agent_spec["agent_name"]

    print("\n" + "=" * 65)
    print("FORGEAI - GENERIC AGENT CHAT RUNNER")
    print("=" * 65)

    print(f"Agent: {agent_name}")
    print(f"Objective: {agent_spec['objective']}")

    print("\nYour agent is ready.")
    print("Enter a question to interact with it.")
    print("Type 'exit', 'quit', or 'q' to end the session.")

    while True:

        try:
            question = input("\nYou: ").strip()

        except (KeyboardInterrupt, EOFError):
            print("\n\nChat session ended.")
            break

        if not question:
            print("Please enter a question.")
            continue

        if question.lower() in {"exit", "quit", "q"}:
            print("\nChat session ended.")
            break

        try:
            print("\nGenerating response...")

            result = executor.execute(
                agent_spec=agent_spec,
                task=question,
                evaluate_grounding=False
            )

            display_response(result)

        except Exception as error:
            print(f"\nExecution error: {error}")
            print("You can try asking another question.")


def main():
    parser = argparse.ArgumentParser(
        description="Run any generated ForgeAI agent interactively."
    )

    parser.add_argument(
        "--spec",
        type=str,
        default=str(DEFAULT_SPEC_PATH),
        help="Path to the generated agent specification JSON file."
    )

    args = parser.parse_args()

    start_chat(args.spec)


if __name__ == "__main__":
    main()
