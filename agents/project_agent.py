
"""Project-aware GaragePilot developer agent."""

import argparse
import json
import time

from agents.context_builder import ContextBuilder
from agents.developer import DeveloperAgent
from agents.memory import AgentMemory
from agents.retrieval import MemoryRetriever
from agents.task import Task, TaskResult
from agents.workspace import Workspace


class ProjectAgent:

    VERIFICATION_SOURCES = {
        "simulator.logic.should_open_garage":
            "simulator/logic.py",
    }

    def __init__(
        self,
        workspace=None,
        memory=None,
        builder=None,
        developer=None,
    ):
        self.workspace = (
            workspace if workspace is not None
            else Workspace(".")
        )

        self.memory = (
            memory if memory is not None
            else AgentMemory()
        )

        self.builder = (
            builder if builder is not None
            else ContextBuilder(self.workspace)
        )

        self.developer = (
            developer if developer is not None
            else DeveloperAgent(
                self.workspace,
                retriever=MemoryRetriever(
                    self.memory
                ),
            )
        )

    def run(
        self,
        instruction,
        *,
        verification_target=None,
    ):
        started = time.perf_counter()

        task = Task(
            instruction=instruction,
            verification_target=verification_target,
        )

        context = {
            "files": [],
            "evidence": [],
            "skipped": [],
            "total_bytes": 0,
        }

        required_source = None

        try:
            if not instruction.strip():
                raise ValueError(
                    "Task instruction cannot be empty."
                )

            if verification_target is not None:
                if verification_target not in (
                    self.VERIFICATION_SOURCES
                ):
                    raise ValueError(
                        "Verification target is not approved."
                    )

                required_source = (
                    self.VERIFICATION_SOURCES[
                        verification_target
                    ]
                )

            context = self.builder.build(
                instruction
            )

            selected = list(
                dict.fromkeys(context["files"])
            )

            if required_source is not None:
                selected = [
                    required_source,
                    *[
                        filename
                        for filename in selected
                        if filename != required_source
                    ],
                ]

            files = []
            total_bytes = 0

            for filename in selected:
                content = self.workspace.read_file(
                    filename
                )

                size = len(content.encode("utf-8"))

                if (
                    len(files) >= ContextBuilder.MAX_FILES
                    or total_bytes + size
                    > ContextBuilder.MAX_SOURCE_BYTES
                ):
                    if filename == required_source:
                        raise ValueError(
                            "Required verification source "
                            "exceeds context budget."
                        )

                    context["skipped"].append({
                        "source": filename,
                        "reason": "Context budget exceeded.",
                    })

                    continue

                files.append(filename)
                total_bytes += size

            context["files"] = files
            context["total_bytes"] = total_bytes

            context["evidence"] = [
                item
                for item in context["evidence"]
                if item["source"] in files
            ]

            task = Task(
                instruction=instruction,
                files=tuple(files),
                task_id=task.task_id,
                created_at=task.created_at,
                verification_target=verification_target,
            )

            if not task.files:
                result = TaskResult(
                    task_id=task.task_id,
                    agent_id=self.developer.AGENT_ID,
                    status="failed",
                    error=(
                        "No sufficiently relevant "
                        "project files were found."
                    ),
                )

            else:
                result = self.developer.run(task)

                if (
                    verification_target is not None
                    and result.status == "completed"
                ):
                    evidence = result.performance.get(
                        "deterministic_evidence"
                    )

                    summary = result.performance.get(
                        "deterministic_summary"
                    )

                    if (
                        not isinstance(evidence, dict)
                        or evidence.get("target")
                        != verification_target
                        or not isinstance(summary, str)
                        or not summary.strip()
                    ):
                        result.status = "failed"
                        result.error = (
                            "Required deterministic "
                            "evidence is missing."
                        )
                        result.performance[
                            "response_valid"
                        ] = False

        except Exception as exc:
            result = TaskResult(
                task_id=task.task_id,
                agent_id=self.developer.AGENT_ID,
                status="failed",
                error=str(exc),
            )

        result.performance.update({
            "automatic_discovery": True,
            "selected_files": context["files"],
            "source_evidence": context["evidence"],
            "source_bytes": context["total_bytes"],
            "skipped_sources": context["skipped"],
            "verification_requested": (
                verification_target is not None
            ),
            "verification_target": verification_target,
            "required_verification_source": required_source,
            "workflow_seconds": round(
                time.perf_counter() - started,
                3,
            ),
        })

        self.memory.save(task, result)

        return result


if __name__ == "__main__":

    parser = argparse.ArgumentParser(
        description="Assign work to GaragePilot."
    )

    parser.add_argument("instruction")

    parser.add_argument(
        "--verify-target",
        choices=sorted(
            ProjectAgent.VERIFICATION_SOURCES
        ),
        default=None,
        help="Execute an approved verification target.",
    )

    args = parser.parse_args()

    agent = ProjectAgent()

    result = agent.run(
        args.instruction,
        verification_target=args.verify_target,
    )

    print("\nPROJECT AGENT TASK RESULT")
    print("=" * 60)

    print("Task ID:", result.task_id)
    print("Agent:", result.agent_id)
    print("Status:", result.status)

    print("\nSELECTED PROJECT FILES")
    print("-" * 60)

    for filename in result.performance.get(
        "selected_files", []
    ):
        print(filename)

    summary = result.performance.get(
        "deterministic_summary"
    )

    if summary:
        print("\nAUTHORITATIVE EXECUTION REPORT")
        print("-" * 60)
        print(summary)

    print("\nUNVERIFIED AI ANALYSIS")
    print("-" * 60)

    print(result.output)

    if result.error:
        print("Error:", result.error)

    print("\nWORKFLOW PERFORMANCE")
    print("-" * 60)

    performance = {
        key: value
        for key, value in result.performance.items()
        if key not in {
            "deterministic_evidence",
            "deterministic_summary",
        }
    }

    print(
        json.dumps(
            performance,
            indent=4,
        )
    )

    print("\nTask saved to persistent memory.")

    if result.status != "completed":
        raise SystemExit(1)
