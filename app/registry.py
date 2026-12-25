"""In-memory registry and factory. Only trusted Python code supplies actions."""
from app.agent import Agent


class Registry:
    def __init__(self, *, max_agents=8, max_children=3, max_depth=3):
        for value in (max_agents, max_children, max_depth):
            if type(value) is not int or value < 0:
                raise ValueError("Limits must be nonnegative integers")
        if not max_agents:
            raise ValueError("Allow at least one agent")
        self._limits = (max_agents, max_children, max_depth)
        self._agents = {}

    def __iter__(self):
        return iter(self._agents.values())

    def __len__(self):
        return len(self._agents)

    def get(self, agent_id):
        return self._agents[agent_id]

    def children(self, agent_id):
        self.get(agent_id)
        return tuple(a for a in self if a.parent_id == agent_id)

    def register(self, agent):
        total, width, depth = self._limits
        if agent.id in self._agents:
            raise ValueError("Agent already registered")
        if len(self._agents) >= total:
            raise ValueError("Agent limit reached")
        parent = agent.parent_id
        if parent is not None and len(self.children(parent)) >= width:
            raise ValueError("Child limit reached")
        # Only older, registered nodes may be parents. Roots have depth zero.
        while parent is not None:
            if depth == 0:
                raise ValueError("Depth limit reached")
            depth -= 1
            parent = self.get(parent).parent_id
        self._agents[agent.id] = agent
        return agent


class AgentFactory:
    def __init__(self, registry, actions):
        self.registry = registry
        self._actions = dict(actions)

    def create(self, role, *, parent_id=None, label=None):
        """Only the trusted action key selects code. A generated label is descriptive."""
        if role not in self._actions:
            raise ValueError(f"Unknown role: {role}")
        return self.registry.register(
            Agent(role if label is None else label, self._actions[role], parent_id=parent_id)
        )
