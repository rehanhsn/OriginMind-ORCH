"""Named agents with stable identities and a synchronous execution lifecycle."""
from enum import Enum
from uuid import uuid4


class State(str, Enum):
    READY = "ready"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"


class Agent:
    def __init__(self, role: str, action, *, parent_id=None):
        if not isinstance(role, str) or not role.strip():
            raise ValueError("Give the agent a role")
        if not callable(action):
            raise TypeError("The action must be callable")
        self.role = role.strip()
        self.action = action
        self.calls = 0
        self._id = uuid4().hex
        self._parent_id = parent_id
        self.state = State.READY

    @property
    def id(self):
        return self._id

    @property
    def parent_id(self):
        return self._parent_id

    def run(self, goal: str, *inputs):
        if not isinstance(goal, str) or not goal.strip():
            raise ValueError("Give the agent a goal")
        if self.state is State.RUNNING:
            raise RuntimeError("Agent already running")
        self.calls += 1
        self.state = State.RUNNING
        try:
            result = self.action(goal, *inputs)
        except BaseException:
            self.state = State.FAILED
            raise
        self.state = State.COMPLETED
        return result
