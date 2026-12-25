
"""Live demonstration of evidence-grounded AI analysis."""

import json

from agents.developer import DeveloperAgent
from agents.workspace import Workspace
from agents.task import Task
from agents.memory import AgentMemory


def main():
    agent = DeveloperAgent(Workspace("."))

    task = Task(
        instruction=(
            "Analyze the garage authorization function using "
            "the supplied deterministic execution evidence. "
            "Report the exact number of tested, passed, "
            "and failed cases. Identify unsafe openings. "
            "Explain what happens when each input is None. "
            "State whether any exceptions occurred. "
            "Recommend a safe correction. "
            "Do not modify any files."
        ),
        files=("simulator/logic.py",),
        verification_target=(
            "simulator.logic.should_open_garage"
        ),
    )

    result = agent.run(task)

    memory = AgentMemory()
    memory.save(task, result)

    print("\nVERIFIED EVIDENCE DEMONSTRATION")
    print("=" * 60)

    print("Task:", result.task_id)
    print("Status:", result.status)

    print("\nAI ANALYSIS")
    print("-" * 60)
    print(result.output)

    evidence = result.performance.get(
        "deterministic_evidence", {}
    )

    print("\nDETERMINISTIC EVIDENCE")
    print("-" * 60)

    for key in (
        "total_cases",
        "passed_cases",
        "failed_cases",
        "unsafe_openings",
        "exception_count",
        "policy_passed",
    ):
        print(f"{key}: {evidence.get(key)}")

    print("\nPERFORMANCE")
    print("-" * 60)

    performance = {
        key: value
        for key, value in result.performance.items()
        if key != "deterministic_evidence"
    }

    print(json.dumps(performance, indent=4))

    if result.error:
        print("Error:", result.error)

    print("\nTask saved to persistent memory.")

    if result.status != "completed":
        raise SystemExit(1)


if __name__ == "__main__":
    main()
