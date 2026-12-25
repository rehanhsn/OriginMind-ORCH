"""A small offline team for game hints. Run python team.py --help."""
import argparse
import re
from dataclasses import dataclass

from orchestrator import run
from registry import AgentFactory, Registry


@dataclass(frozen=True)
class Task:
    key: str = "J"
    action: str = "jump"
    max_chars: int = 44
    max_revisions: int = 2

    def __post_init__(self):
        if not isinstance(self.key, str) or not re.fullmatch(r"[A-Za-z0-9]+", self.key):
            raise ValueError("Use a single key name like J or Space")
        if not isinstance(self.action, str) or not re.fullmatch(r"[a-z]+( [a-z]+)*", self.action):
            raise ValueError("Use lowercase words like jump or move left")
        for value, low, high in ((self.max_chars, 1, 500), (self.max_revisions, 0, 5)):
            if type(value) is not int or not low <= value <= high:
                raise ValueError(f"Expected an integer from {low} to {high}")

    @property
    def goal(self):
        return f"Explain how to {self.action} with {self.key} in at most {self.max_chars} character{'s' if self.max_chars != 1 else ''}."


def execute(task: Task):
    registry = Registry()

    def plan(goal):
        return ("Writer", "Critic", "Verifier")

    def write(goal, previous, feedback):
        if not feedback:
            return f"Press {task.key}."
        full = f"Press {task.key} to {task.action}."
        return full if len(full) <= task.max_chars else f"{task.key}: {task.action}"

    def critique(goal, draft):
        if not re.search(rf"(?: to |: ){re.escape(task.action)}[.]?$", draft):
            return (f"Explain the action '{task.action}'.",)
        return ()

    def verify(goal, draft):
        errors = []
        if not re.match(rf"^(?:Press )?{re.escape(task.key)}(?:[.: ]|$)", draft):
            errors.append(f"Use key {task.key}.")
        if len(draft) > task.max_chars:
            errors.append("Shorten the hint.")
        return tuple(errors)

    def coordinate(goal):
        planner = factory.create("Planner", parent_id=root.id)
        writer_role, critic_role, check_role = planner.run(goal)
        writer = factory.create(writer_role, parent_id=planner.id)
        critic = factory.create(critic_role, parent_id=writer.id)
        verifier = factory.create(check_role, parent_id=root.id)
        return run(goal, writer.run, critic.run, verifier.run, task.max_revisions)

    factory = AgentFactory(registry, {
        "Coordinator": coordinate, "Planner": plan, "Writer": write,
        "Critic": critique, "Verifier": verify,
    })
    root = factory.create("Coordinator")
    return root.run(task.goal), registry


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--key", default="J")
    parser.add_argument("--action", default="jump")
    parser.add_argument("--max-chars", type=int, default=44)
    parser.add_argument("--max-revisions", type=int, default=2)
    args = parser.parse_args()
    try:
        task = Task(**vars(args))
    except ValueError as exc:
        parser.error(str(exc))
    print(task.goal)
    history, registry = execute(task)
    for i, attempt in enumerate(history, 1):
        print(f"{i}. {attempt.draft}")
        for issue in attempt.criticism + attempt.failures:
            print(f"   {issue}")
    for agent in registry:
        parent = registry.get(agent.parent_id).role if agent.parent_id else "root"
        print(f"{agent.role} ({parent}) | {agent.state.value} | calls {agent.calls}")
    print("ACCEPTED" if history[-1].accepted else "UNRESOLVED")
    return 0 if history[-1].accepted else 1


if __name__ == "__main__":
    raise SystemExit(main())
