"""A named role with replaceable behavior and a per-instance call count."""


class Agent:
    def __init__(self, role: str, action):
        if not isinstance(role, str) or not role.strip():
            raise ValueError("Give the agent a role")
        if not callable(action):
            raise TypeError("The action must be callable")
        self.role = role.strip()
        self.action = action
        self.calls = 0

    def run(self, goal: str, *inputs):
        if not isinstance(goal, str) or not goal.strip():
            raise ValueError("Give the agent a goal")
        self.calls += 1
        return self.action(goal, *inputs)
