
"""Execute agent assignments and persist their results."""

from agents.developer import DeveloperAgent
from agents.memory import AgentMemory
from agents.task import Task, TaskResult
from agents.workspace import Workspace
from agents.retrieval import MemoryRetriever


class AgentRunner:
    def __init__(self, agent, memory: AgentMemory):
        self.agent = agent
        self.memory = memory

    def run(self, task: Task) -> TaskResult:
        result = self.agent.run(task)
        self.memory.save(task, result)
        return result


if __name__ == "__main__":
    memory = AgentMemory()
    agent = DeveloperAgent(
    Workspace("."),
    retriever=MemoryRetriever(memory),
)
    runner = AgentRunner(agent, memory)

    task = Task(
        instruction=(
            "Review this module for reliability and "
            "maintainability. Identify potential issues "
            "using specific evidence from the source. "
            "Do not modify any files."
        ),
        files=("ai/metrics.py",),
    )

    result = runner.run(task)

    print("\nTASK RESULT")
    print("=" * 50)
    print("Task ID:", result.task_id)
    print("Agent:", result.agent_id)
    print("Status:", result.status)
    print(result.output)

    if result.error:
        print("Error:", result.error)

    print("\nSaved to persistent memory.")
    print("Database:", memory.db_path)
from agents.retrieval import MemoryRetriever