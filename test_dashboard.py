import io
import json
import unittest
from unittest.mock import patch

from dashboard import native_request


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
