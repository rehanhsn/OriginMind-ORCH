"""Reproduce a shipping threshold bug without leaving a failing checkout."""
from pathlib import Path
from tempfile import TemporaryDirectory

from app.project import main


SHIPPING = """def fee(total):
    return 0 if total > 50 else 5
"""
TESTS = """import unittest
from shipping import fee


class ShippingTests(unittest.TestCase):
    def test_below_threshold(self):
        self.assertEqual(fee(49), 5)

    def test_at_threshold(self):
        self.assertEqual(fee(50), 0)

    def test_above_threshold(self):
        self.assertEqual(fee(51), 0)
"""


def create(root):
    (root / "shipping.py").write_text(SHIPPING, encoding="utf8")
    (root / "tests").mkdir()
    (root / "tests" / "test_shipping.py").write_text(TESTS, encoding="utf8")


def demo():
    with TemporaryDirectory() as folder:
        root = Path(folder)
        create(root)
        result = main([folder, "--fix", "shipping.py:fee", "--run"])
        if (root / "shipping.py").read_text(encoding="utf8") != SHIPPING:
            raise RuntimeError("Original source changed")
        print("Original source unchanged.")
        return result


if __name__ == "__main__":
    raise SystemExit(demo())
