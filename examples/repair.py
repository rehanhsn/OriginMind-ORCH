"""Fix a shipping calculation while the independent tests stay unchanged."""
from pathlib import Path
from tempfile import TemporaryDirectory

from . import runner
from .edges import CONTRACT, TARGET, cases, create
from .shipping import FEATURE, MODULES, ROUNDED_DOWN_PACKING, propose


def first_draft(goal, packet):
    reply = propose(goal, packet)
    reply["summary"] = "Count full boxes only."
    for item in reply["files"]:
        if item["module"] == "packing.py":
            item["source"] = ROUNDED_DOWN_PACKING
    return reply


def run(root, repair=propose):
    def writer(goal, packet):
        if "repair" in packet:
            return repair(goal, packet)
        return first_draft(goal, packet)

    return runner.project(root, feature=FEATURE, module=MODULES, propose=writer, run=True, attempts=2,
                   challenge=TARGET, contract=CONTRACT, generate=cases)


def main():
    with TemporaryDirectory() as folder:
        root = Path(folder)
        create(root, implemented=False)
        report = run(root)
        print("Scripted writers, real Python tests")
        for index, trial in enumerate(report["trials"], 1):
            print(f"Proposal {index} | original tests passed: {trial['result']['passed']}")
            print("With fixed cases:", trial.get("verdict", "not reached"))
            for case in trial.get("repair", {}).get("failed_cases", []):
                print("Failed input:", case["args"], "expected:", case["expected"])
        print("Tests confirmed:", len(report.get("confirmation", {}).get("ids", [])))
        print("Status:", report["status"])
        print(report["patch"], end="")
        return int(report["status"] != "review")


if __name__ == "__main__":
    raise SystemExit(main())
