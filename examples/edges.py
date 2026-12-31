"""Can passing shipping tests distinguish a full box from a partial one?"""
from pathlib import Path
from tempfile import TemporaryDirectory

from . import runner
from .shipping import FEATURE, MODULES, PACKING, SHIPPING, propose


TARGET = "packing.py:boxes"
CONTRACT = ("For nonnegative integer units and positive integer capacity, return the fewest whole boxes needed. "
            "An empty order needs zero boxes. Raise ValueError for nonpositive capacity. "
            "Include an exact multiple and one item over a full box.")
TESTS = """import unittest
from shipping import Shipping


class Quotes(unittest.TestCase):
    def test_full_boxes(self):
        self.assertEqual(Shipping(6, 4).fee(12), 8)

    def test_zero_capacity(self):
        with self.assertRaises(ValueError):
            Shipping(0, 4).fee(12)
"""


def create(root, *, implemented=True):
    (root / "test_quotes.py").write_text(TESTS, encoding="utf8")
    if implemented:
        (root / "packing.py").write_text(PACKING, encoding="utf8")
        (root / "shipping.py").write_text(SHIPPING, encoding="utf8")


def cases(goal, packet):
    return dict(cases=[dict(args=[0, 6], expected=0),
                       dict(args=[12, 6], expected=2),
                       dict(args=[13, 6], expected=3),
                       dict(args=[12, 0], expected="ValueError")])


def main():
    with TemporaryDirectory() as folder:
        root = Path(folder)
        create(root, implemented=False)
        report = runner.project(root, feature=FEATURE, module=MODULES, propose=propose, run=True,
                         challenge=TARGET, contract=CONTRACT, generate=cases)
        print("Scripted writers, real tests")
        print("Existing tests after feature generation:", len(report["trials"][0]["result"]["ids"]))
        evidence = report["challenge"]
        for row in evidence["faults"]:
            print(row["fault"], row["status"], *row["caught_by"])
        print("Challenge:", evidence["verdict"])
        print("Confirmed tests:", len(report.get("confirmation", {}).get("ids", [])))
        print("Status:", report["status"])
        print(report["patch"], end="")
        return int(report["status"] != "review")


if __name__ == "__main__":
    raise SystemExit(main())
