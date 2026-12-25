"""Offline example. These functions simulate agents with deterministic rules."""
from app.agent import Agent
from app.orchestrator import run

GOAL = "Write a game control hint under 45 characters. Include both J and Jump."


def worker(goal, previous, feedback):
    if not feedback:
        return "Press J."
    return "Press J to jump."


def critic(goal, draft):
    if "jump" not in draft.lower().split(".")[0].split():
        return ("Explain what the key does. Include the word jump.",)
    return ()


def verify(goal, draft):
    issues = []
    if len(draft) >= 45:
        issues.append("Use fewer than 45 characters.")
    if "J" not in draft.replace(".", "").split():
        issues.append("Include the J key.")
    return tuple(issues)


def make_team():
    return Agent("Hint writer", worker), Agent("Clarity critic", critic)


if __name__ == "__main__":
    print(GOAL)
    writer, reviewer = make_team()
    history = run(GOAL, writer.run, reviewer.run, verify)
    for number, attempt in enumerate(history, 1):
        print(f"Draft {number}: {attempt.draft}")
        print("  Critic:", *attempt.criticism or ("pass",))
        print("  Checks:", *attempt.failures or ("pass",))
    print("ACCEPTED" if history[-1].accepted else "UNRESOLVED")
    for agent in (writer, reviewer):
        print(f"{agent.role} calls: {agent.calls}")
