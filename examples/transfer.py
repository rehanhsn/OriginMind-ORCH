"""Simulate first-attempt outages, then run real offline portfolio retries."""
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

if __package__ == "examples":
    from app import recovery
    from app.plan import main
else:
    from .. import recovery
    from ..plan import main


SOURCE = "Plan introduction and contact"
TARGET = SOURCE + " and project cards"
OTHER = "Plan project cards and keyboard navigation"


def demo():
    original = recovery.attempt

    def outage(row, strategy, workers):
        if strategy == "initial":
            return dict(exit_code=3, failures=["Local workflow failed"], output="")
        return original(row, strategy, workers)

    with TemporaryDirectory() as temp, patch.object(recovery, "DATABASE", Path(temp) / "demo.db"), \
            patch.object(recovery, "attempt", outage):
        args = ["--run", "--replan", "offline", "--transfer", "--learn"]
        print("Simulated first-attempt outages. Real offline retries.")
        for _ in range(2):
            if main([SOURCE, *args, "practice"]):
                raise RuntimeError("The source retry failed")
        # One retry for two outages leaves one task unresolved in each comparison.
        goal = f"{OTHER} alongside {TARGET}"
        for label, profile in [("Fresh profile", "fresh"), ("Related experience", "practice")]:
            print(f"\n{label}")
            if main([goal, *args, profile]) != 1:
                raise RuntimeError("Expected one unresolved task")


if __name__ == "__main__":
    demo()
