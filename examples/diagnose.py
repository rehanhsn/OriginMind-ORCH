"""Run a scripted two-attempt repair with real tests. No API credentials required."""
from pathlib import Path
from tempfile import TemporaryDirectory

from app.project import project
from examples.project import create


ISSUE = "Orders of exactly $50 should ship for free but are charged $5."


def propose(goal, packet):
    site = next(iter(packet["sites"]))
    print("Failed checks:", *packet["failures"])
    if "previous" not in packet:
        return dict(site=site, diagnosis="Try lowering the threshold by one.",
                    expression="0 if total >= 49 else 5")
    return dict(site=site, diagnosis="Include 50 and keep the charge at 49.",
                expression="0 if total >= 50 else 5")


def main():
    with TemporaryDirectory() as temp:
        root = Path(temp)
        create(root)
        print("Scripted proposals with real unittest runs")
        report = project(root, issue=ISSUE, run=True, propose=propose, attempts=2)
        for diagnosis, trial in zip(report["diagnoses"], report["trials"]):
            print(diagnosis["diagnosis"], "Passed" if trial["accepted"] else "Rejected")
        print(report["status"], report["patch"], sep="\n")
        return int(report["status"] != "review")


if __name__ == "__main__":
    raise SystemExit(main())
