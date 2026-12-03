import unittest
from decimal import Decimal

from sensitivity import calculate_net_debt, enterprise_value, equity_value


class FormulaTests(unittest.TestCase):
    def test_enterprise_value(self):
        self.assertEqual(enterprise_value(Decimal("16.22"), Decimal("10")), Decimal("162.20"))

    def test_equity_value_with_net_debt(self):
        self.assertEqual(equity_value(Decimal("162.20"), Decimal("10")), Decimal("152.20"))

    def test_equity_value_with_net_cash(self):
        net_debt = calculate_net_debt(Decimal("20"), Decimal("25"), [])
        self.assertEqual(net_debt, Decimal("-5"))
        self.assertEqual(equity_value(Decimal("162.20"), net_debt), Decimal("167.20"))

    def test_net_debt_with_signed_adjustments(self):
        self.assertEqual(
            calculate_net_debt(Decimal("30"), Decimal("22"), [Decimal("4"), Decimal("-2")]),
            Decimal("10"),
        )
