"""No design number lives in the engine.

The only numbers allowed in engine/derive.py and engine/tick.py are mathematical
constants, unit conversions and technical constants, each named here with its
reason. Every design coefficient is read from config/values/<version>.json.
"""
import ast
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

SCANNED = ("engine/derive.py", "engine/tick.py")

ALLOWED = {
    "0": "the origin of a scale",
    "0.0": "the origin of a scale",
    "1": "identity, and the odd index of a two-way split",
    "2": "halves and exponents",
    "0.5": "square root",
    "12": "months per year",
    "16": "hex digits in a hash slice",
    "100": "percent",
    "100.0": "percent",
    "99.9": "float tolerance when comparing coverage to full",
    "1000000.0": "report unit: millions",
    "1000000000.0": "report unit: billions",
    "1000000000000.0": "report unit: trillions",
}


def literals(path):
    with open(path, encoding="utf-8") as handle:
        tree = ast.parse(handle.read())
    out = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)) \
                and not isinstance(node.value, bool):
            out.append((node.lineno, repr(node.value)))
    return out


class NoDesignNumbers(unittest.TestCase):
    def test_only_allowed_numbers_appear_in_the_engine(self):
        offenders = []
        for path in SCANNED:
            for line, value in literals(os.path.join(ROOT, path)):
                if value not in ALLOWED:
                    offenders.append("%s:%d %s" % (path, line, value))
        self.assertEqual(offenders, [], "design numbers in code: " + ", ".join(offenders))


if __name__ == "__main__":
    unittest.main()
