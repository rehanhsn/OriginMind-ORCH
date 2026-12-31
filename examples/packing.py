"""A test-first feature request with a scripted writer and real unittest runs."""
from pathlib import Path
from tempfile import TemporaryDirectory

from . import runner


FEATURE = ("Implement boxes(units, capacity) for nonnegative integer units using integer "
           "division and one extra box for any remainder. Raise ValueError for nonpositive "
           "integer capacity. Add a Packer class with "
           "__init__(self, capacity) and count(self, units) that calls boxes.")
MODULE = "packing.py"
TESTS = """import unittest
from packing import boxes, Packer


class PackingTests(unittest.TestCase):
    def test_round_up(self):
        self.assertEqual(boxes(13, 6), 3)

    def test_full_box(self):
        self.assertEqual(boxes(6, 6), 1)

    def test_large_integer_counts(self):
        self.assertEqual(Packer(1).count(2**53 + 1), 2**53 + 1)
        self.assertEqual(Packer(3).count(3 * 2**53), 2**53)
        self.assertEqual(Packer(3).count(3 * 2**53 + 1), 2**53 + 1)

    def test_empty(self):
        self.assertEqual(boxes(0, 6), 0)

    def test_invalid_capacity(self):
        for capacity in (0, -1):
            with self.assertRaises(ValueError):
                boxes(12, capacity)

    def test_distinct_packers(self):
        small, large = Packer(4), Packer(8)
        self.assertEqual(small.count(9), 3)
        self.assertEqual(large.count(9), 2)
"""
BOX_COUNT = "units // capacity + bool(units % capacity)"
PACKING = f"""def boxes(units, capacity):
    if capacity <= 0:
        raise ValueError('Capacity must be positive')
    return {BOX_COUNT}
"""
ROUNDED_DOWN_PACKING = PACKING.replace(BOX_COUNT, "units // capacity")
SOURCE = PACKING + """


class Packer:
    def __init__(self, capacity):
        self.capacity = capacity

    def count(self, units):
        return boxes(units, self.capacity)
"""


def create(root):
    (root / "test_packing.py").write_text(TESTS, encoding="utf8")


def propose(goal, packet):
    return dict(summary="Round up partial boxes and store capacity per packer.", source=SOURCE)


def main():
    with TemporaryDirectory() as folder:
        root = Path(folder)
        create(root)
        report = runner.project(root, feature=FEATURE, module=MODULE, run=True, propose=propose)
        print("Scripted writer, real project tests")
        print("Original:", report["baseline"]["failures"])
        for trial in report["trials"]:
            print("Trial:", trial["result"]["ids"], trial["result"]["failures"])
        print("Status:", report["status"])
        print(report["patch"], end="")
        return int(report["status"] != "review")


if __name__ == "__main__":
    raise SystemExit(main())
