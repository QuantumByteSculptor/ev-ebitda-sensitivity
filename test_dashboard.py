import io
import json
import unittest
from unittest.mock import patch

from dashboard import calculate, csv_content, native_request


EXAMPLE = {
    "sector": "Machinery",
    "ebitda": "10",
    "grossDebt": "30",
    "cash": "22",
    "adjustments": ["4", "-2"],
    "multipleStep": "1",
    "debtStep": "15",
}


class DashboardScenarioTests(unittest.TestCase):
    def test_compare_corner_to_base(self):
        result = calculate(EXAMPLE)
        self.assertEqual(result["multipleEffects"][0], "-20.00")
        self.assertEqual(result["debtEffects"][2], "-15")
        self.assertEqual(result["equityChanges"][0][2], "-35.00")
        self.assertEqual(result["equityChanges"][2][1], "0.00")

    def test_equal_equity_from_offsetting_changes(self):
        result = calculate(dict(EXAMPLE, debtStep="10"))
        self.assertEqual(result["multipleEffects"][3], "10.00")
        self.assertEqual(result["debtEffects"][2], "-10")
        self.assertEqual(result["equityChanges"][3][2], "0.00")

    def test_reverse_sensitivity(self):
        result = calculate(dict(EXAMPLE, equityTarget="150"))
        self.assertEqual(result["target"], {
            "multiple": "16.000000", "rounded": False, "positiveMultiple": True,
            "netDebt": "12.20",
        })

    def test_reverse_sensitivity_with_rounding_and_net_cash(self):
        result = calculate(dict(EXAMPLE, ebitda="3", equityTarget="150"))
        self.assertEqual(result["target"], {
            "multiple": "53.333333", "rounded": True, "positiveMultiple": True,
            "netDebt": "-101.34",
        })

    def test_nonpositive_multiple_is_flagged(self):
        for equity, expected in (("-10", "0"), ("-20", "-1.000000")):
            with self.subTest(equity=equity):
                target = calculate(dict(EXAMPLE, equityTarget=equity))["target"]
                self.assertEqual(target["multiple"], expected)
                self.assertFalse(target["positiveMultiple"])

    def test_optional_target_leaves_export_unchanged(self):
        base = calculate(EXAMPLE)
        self.assertIsNone(base["target"])
        for equity in ("", "150", "1e1000000"):
            with self.subTest(equity=equity):
                result = calculate(dict(EXAMPLE, equityTarget=equity))
                self.assertEqual(csv_content(result), csv_content(base))
        invalid = calculate(dict(EXAMPLE, equityTarget="1e1000000"))
        self.assertIn("Equity amount", invalid["target"]["error"])


class DashboardValidationTests(unittest.TestCase):
    def test_extreme_amounts_return_native_validation_errors(self):
        for amount in ("1e1000000", "-1e1000000", "1e-1000000"):
            with self.subTest(amount=amount):
                request = json.dumps({
                    "path": "/api/grid",
                    "scenario": {"sector": "Machinery", "ebitda": amount},
                })
                with patch("sys.stdin", io.StringIO(request)), patch("sys.stdout", io.StringIO()) as output:
                    native_request()
                    self.assertIn("Target EBITDA must be within", json.loads(output.getvalue())["error"])
