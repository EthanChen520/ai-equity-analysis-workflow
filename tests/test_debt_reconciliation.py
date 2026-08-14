import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from ai_equity_analysis.debt_reconciliation import (
    calculate_total_debt_for_valuation,
    reconciliation_difference,
)


class DebtCalculationTests(unittest.TestCase):
    def test_embedded_finance_lease_is_not_double_counted(self):
        self.assertEqual(
            calculate_total_debt_for_valuation(39, 7_206, 44, True),
            7_245,
        )

    def test_operating_lease_is_excluded_from_v1_total_debt(self):
        without_operating = calculate_total_debt_for_valuation(39, 7_206, 44, True)
        with_operating = calculate_total_debt_for_valuation(
            39, 7_206, 44, True, 137, 451
        )
        self.assertEqual(with_operating, without_operating)

    def test_finance_lease_is_added_once_when_not_embedded(self):
        self.assertEqual(
            calculate_total_debt_for_valuation(39, 7_162, 44, False),
            7_245,
        )

    def test_unknown_finance_lease_treatment_remains_unavailable(self):
        self.assertIsNone(
            calculate_total_debt_for_valuation(39, 7_206, 44, None)
        )
        self.assertIsNone(
            calculate_total_debt_for_valuation(39, 7_162, None, False)
        )

    def test_reconciliation_difference_is_detected(self):
        self.assertEqual(reconciliation_difference(7_246, 7_245), 1)
        self.assertEqual(reconciliation_difference(7_245, 7_245), 0)
        self.assertIsNone(reconciliation_difference(None, 7_245))


if __name__ == "__main__":
    unittest.main()
