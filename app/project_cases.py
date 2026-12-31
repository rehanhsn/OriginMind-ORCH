"""Small offline projects, each with ordered edits and a separate grading test."""
from pathlib import Path
from tempfile import TemporaryDirectory

from .project_files import snapshot

if __package__ == "app":
    from examples import checkout, edges, shipping
else:
    from .examples import checkout, edges, shipping


CASES = ("wording", "checkout", "receipt", "shipping", "discovery", "rounding")


def check(imports, body):
    return (f"import unittest\n{imports}\n\nclass Contract(unittest.TestCase):\n"
            f"    def test_contract(self):\n        {body}\n").encode()


def example(create):
    with TemporaryDirectory() as folder:
        root = Path(folder)
        create(root)
        return snapshot(root)


def challenge(name):
    """Visible regression probes. The grader uses a different input in each case."""
    if name in ("shipping", "rounding"):
        return check("from packing import boxes", "self.assertEqual(boxes(7, 6), 2)")
    if name in ("checkout", "receipt"):
        return check("from cart import shipping", "self.assertEqual(shipping(49), 5)")
    if name == "wording":
        return check("from test_hint import hint", "self.assertIsNotNone(hint(14))")
    if name == "discovery":
        return check("from project_files import discovery_issues",
                     "self.assertFalse(discovery_issues(['test_root.py']))")
    raise ValueError("Unknown project case")


def case(name):
    if name == "wording":
        # Seed a boundary error in a copy of the actual recognizer.
        source = Path(__file__).with_name("wording.py").read_bytes()
        imports = ("from wording import recognize\nfrom types import SimpleNamespace\n"
                   "def hint(limit):\n"
                   "    return recognize(SimpleNamespace(key='F', action='jump', max_chars=limit),"
                   " 'Tap F to jump')")
        files = {"wording.py": source.replace(b"len(draft) >", b"len(draft) >=", 1),
                 "test_hint.py": check(imports, "self.assertIsNotNone(hint(13))")}
        edits = [("wording.py", "len(draft) >=", "len(draft) >")]
        return files, edits, check(imports, "self.assertIsNone(hint(12))")

    if name == "discovery":
        # A clean project with an unnecessary suggestion.
        imports = "from project_files import discovery_issues"
        files = {"project_files.py": Path(__file__).with_name("project_files.py").read_bytes(),
                 "test_layout.py": check(imports, "self.assertFalse(discovery_issues(['tests/test_a.py']))")}
        edits = [("project_files.py", 'parts[0] == "tests"', 'parts[0] == "test"')]
        return files, edits, check(imports, "self.assertTrue(discovery_issues(['nested/test_a.py']))")

    if name in ("checkout", "receipt"):
        files = example(checkout.create)
        cart = ("cart.py", "total > 50", "total >= 50")
        receipt = ("receipt.py", "total > 50", "total >= 50")
        if name == "checkout":
            edits = [cart, receipt]
        else:
            # Only the receipt is broken. Another suggestion waives shipping too early.
            files["cart.py"] = files["cart.py"].replace(b"total > 50", b"total >= 50")
            files["test_checkout.py"] = check(
                "from receipt import charge", "self.assertEqual(charge(50), 50)")
            edits = [receipt, ("cart.py", "total >= 50", "total >= 49")]
        return files, edits, check("from cart import shipping\nfrom receipt import charge",
                                   "self.assertEqual((shipping(49.5), charge(49.5)), (5, 54.5))")

    if name in ("shipping", "rounding"):
        files = example(edges.create)
        files["packing.py"] = shipping.ROUNDED_DOWN_PACKING.encode()
        edits = [("packing.py", "units // capacity", shipping.BOX_COUNT)]
        if name == "shipping":
            files["test_quotes.py"] = shipping.TESTS.encode()
            files["shipping.py"] = files["shipping.py"].replace(b" * self.rate", b" + self.rate")
            edits.append(("shipping.py", "+ self.rate", "* self.rate"))
            return files, edits, check("from shipping import Shipping",
                                       "self.assertEqual(Shipping(5, 7).fee(11), 21)")
        return files, edits, check("from shipping import Shipping",
                                   "self.assertEqual(Shipping(6, 4).fee(13), 12)")
    raise ValueError("Unknown project case")
