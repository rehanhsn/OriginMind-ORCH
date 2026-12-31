"""Exercise the built-in shipping proposals with a separate integer oracle."""
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from examples.shipping import PACKING, SHIPPING


# Use divmod on integer orders to compute expected fees independently.
CHECK = """
from shipping import Shipping

checks = 0
for capacity in (1, 3, 6, 12, 24):
    quote = Shipping(capacity, 7)
    for units in range(101):
        full, partial = divmod(units, capacity)
        expected = (full + bool(partial)) * 7
        if quote.fee(units) != expected:
            raise SystemExit(f"Unexpected fee for {units} items at capacity {capacity}")
        checks += 1
print(checks, "order and capacity combinations passed")
units = 2**53 + 1
fee = Shipping(1, 1).fee(units)
print("Large integer probe | expected", units, "| observed", fee)
if fee != units:
    raise SystemExit("Large integer fee did not match the expected value")
"""


def main():
    with TemporaryDirectory() as folder:
        root = Path(folder)
        (root / "packing.py").write_text(PACKING, encoding="utf-8")
        (root / "shipping.py").write_text(SHIPPING, encoding="utf-8")
        (root / "check.py").write_text(CHECK, encoding="utf-8")
        subprocess.run([sys.executable, "check.py"], cwd=root, check=True)


if __name__ == "__main__":
    main()
