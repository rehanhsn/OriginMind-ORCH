"""Two competing shipping proposals, one combined suite. No API key required."""
from pathlib import Path
from tempfile import TemporaryDirectory

from app.project import project


ISSUE = ("Shipping is free on orders of 50 or more. Both the cart shipping fee and "
         "the receipt total incorrectly add 5 at exactly 50. Add a regression check at 50.")


def create(root):
    (root / "cart.py").write_text("def shipping(total):\n    return 0 if total > 50 else 5\n")
    (root / "receipt.py").write_text("def charge(total):\n    return total if total > 50 else total + 5\n")
    (root / "test_checkout.py").write_text("""import unittest
from cart import shipping
from receipt import charge


class Checkout(unittest.TestCase):
    def test_below(self):
        self.assertEqual(shipping(49), 5)
        self.assertEqual(charge(49), 54)

    def test_boundary(self):
        self.assertEqual(charge(50), 50)

    def test_agreement(self):
        for total in (49, 50, 51):
            self.assertEqual(total + shipping(total), charge(total))
""")


def propose(goal, packet):
    keys = {site["file"]: key for key, site in packet["sites"].items()}
    return dict(diagnosis="Both the cart and the receipt exclude the exact threshold.",
                edits=[dict(site=keys["cart.py"], expression="0 if total >= 49 else 5"),
                       dict(site=keys["cart.py"], expression="0 if total >= 50 else 5"),
                       dict(site=keys["receipt.py"], expression="total if total >= 50 else total + 5")],
                checks=[dict(site=keys["cart.py"], argument=50, expected=0)])


def main():
    with TemporaryDirectory() as folder:
        root = Path(folder)
        create(root)
        report = project(root, issue=ISSUE, run=True, coordinated=True, propose=propose)
        print("Scripted proposals with real project tests")
        for number, trial in enumerate(report["trials"], 1):
            print(f"Trial {number}:", trial["result"]["failures"] or "passed")
        print(report["status"], report["patch"], sep="\n")
        return int(report["status"] != "review")


if __name__ == "__main__":
    raise SystemExit(main())
