"""One shipping quote, two cooperating modules and real project tests."""
from pathlib import Path
from tempfile import TemporaryDirectory

from . import runner


MODULES = ("packing.py", "shipping.py")
BOX_COUNT = "units // capacity + bool(units % capacity)"
FEATURE = ("In packing.py add boxes(units, capacity) for nonnegative integer units and positive "
           "integer capacity, using integer division plus one for any remainder. Raise ValueError "
           "for capacity <= 0. In shipping.py import boxes. Add Shipping(capacity, rate) storing "
           "both fields and fee(self, units) returning boxes(units, self.capacity) * self.rate.")
TESTS = """import unittest
from shipping import Shipping


class ShippingTests(unittest.TestCase):
    def test_partial_box(self):
        self.assertEqual(Shipping(6, 4).fee(13), 12)

    def test_full_box(self):
        self.assertEqual(Shipping(6, 4).fee(6), 4)

    def test_empty_order(self):
        self.assertEqual(Shipping(6, 4).fee(0), 0)

    def test_independent_quotes(self):
        small, large = Shipping(2, 3), Shipping(8, 5)
        self.assertEqual(small.fee(7), 12)
        self.assertEqual(large.fee(7), 5)

    def test_invalid_capacity(self):
        for capacity in (0, -1):
            with self.assertRaises(ValueError):
                Shipping(capacity, 4).fee(10)
"""
PACKING = f"""def boxes(units, capacity):
    if capacity <= 0:
        raise ValueError
    return {BOX_COUNT}
"""
ROUNDED_DOWN_PACKING = PACKING.replace(BOX_COUNT, "units // capacity")
SHIPPING = """from packing import boxes


class Shipping:
    def __init__(self, capacity, rate):
        self.capacity = capacity
        self.rate = rate

    def fee(self, units):
        return boxes(units, self.capacity) * self.rate
"""


def create(root):
    (root / "test_shipping.py").write_text(TESTS, encoding="utf8")


def propose(goal, packet):
    return dict(summary="Charge once per box, including a partial box.",
                files=[dict(module="shipping.py", source=SHIPPING),
                       dict(module="packing.py", source=PACKING)])


def main():
    with TemporaryDirectory() as folder:
        root = Path(folder)
        create(root)
        report = runner.project(root, feature=FEATURE, module=MODULES, run=True, propose=propose)
        print("Scripted writer, real tests")
        print("Before:", *report["baseline"]["failures"])
        for graph in report["dependencies"]:
            print("Edit order:", " -> ".join(graph))
        for trial in report["trials"]:
            print("Called:", trial["result"]["called"], "Unused:", trial["result"]["unused"])
        print("Confirmed tests:", len(report.get("confirmation", {}).get("ids", [])))
        print("Status:", report["status"])
        print(report["patch"], end="")
        return int(report["status"] != "review")


if __name__ == "__main__":
    raise SystemExit(main())
