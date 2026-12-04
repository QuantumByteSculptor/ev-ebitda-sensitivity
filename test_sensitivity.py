import subprocess
import sys
import tempfile
import unittest
from decimal import Decimal
from pathlib import Path

from dashboard import benchmark_snapshot
from sensitivity import DEFAULT_SECTOR, SECTORS, calculate_net_debt, enterprise_value, equity_value


ROOT = Path(__file__).resolve().parent
EXPECTED_SECTORS = {
    "Machinery": "16.22",
    "Software (System & Application)": "24.48",
    "Advertising": "12.00",
}
EXPECTED_DATE = "January 2026"
MACHINERY_CSV = (
    "entry_ev_ebitda,net_debt_usdm=-5,net_debt_usdm=10,net_debt_usdm=25\r\n"
    "14.22,147.20,132.20,117.20\r\n"
    "15.22,157.20,142.20,127.20\r\n"
    "16.22,167.20,152.20,137.20\r\n"
    "17.22,177.20,162.20,147.20\r\n"
    "18.22,187.20,172.20,157.20\r\n"
).encode("ascii")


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


class BenchmarkTests(unittest.TestCase):
    def test_january_2026_snapshot_matches_source_record(self):
        snapshot = benchmark_snapshot()
        self.assertEqual(DEFAULT_SECTOR, ("Machinery", Decimal("16.22")))
        self.assertEqual(SECTORS, {name: Decimal(value) for name, value in EXPECTED_SECTORS.items()})
        self.assertEqual(snapshot["defaultSector"], "Machinery")
        self.assertEqual(snapshot["date"], EXPECTED_DATE)
        self.assertCountEqual(snapshot["sectors"], EXPECTED_SECTORS)

        source_record = (ROOT / "data" / "benchmarks.md").read_text(encoding="utf-8")
        rows = [line.strip("|").split("|") for line in source_record.splitlines()
                if line.startswith("| ") and "[NYU Stern]" in line]
        self.assertCountEqual(
            [tuple(cell.strip() for cell in row) for row in rows],
            [
                (name, "US · Only positive EBITDA firms → EV/EBITDA", multiple,
                 EXPECTED_DATE, f"[NYU Stern]({snapshot['source']})")
                for name, multiple in EXPECTED_SECTORS.items()
            ],
        )


class CLITests(unittest.TestCase):
    def run_cli(self, *args):
        return subprocess.run(
            [sys.executable, str(ROOT / "sensitivity.py"), "--ebitda", "10",
             "--gross-debt", "30", "--cash", "22", "--adjustment", "Accrued interest=4",
             "--adjustment", "Cash-like item=-2", *args],
            capture_output=True, text=True,
        )

    def test_default_grid_and_csv(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "sensitivity.csv"
            result = self.run_cli("--csv", str(output))
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(output.read_bytes(), MACHINERY_CSV)
            self.assertIn("Sector benchmark: 16.22x EV/EBITDA, US Machinery", result.stdout)

    def test_named_and_matching_explicit_sectors_use_snapshot(self):
        for name, multiple in EXPECTED_SECTORS.items():
            for value in (name, f"{name}={multiple}"):
                with self.subTest(value=value):
                    result = self.run_cli("--sector", value)
                    self.assertEqual(result.returncode, 0, result.stderr)
                    self.assertIn(f"Sector benchmark: {multiple}x EV/EBITDA, US {name}", result.stdout)
                    self.assertIn(f"{EXPECTED_DATE} snapshot", result.stdout)

    def test_custom_multiple_is_not_attributed_to_the_snapshot(self):
        for name in ("Machinery", "Custom Sector"):
            with self.subTest(name=name):
                result = self.run_cli("--sector", f"{name}=17.5")
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertIn(f"User-supplied entry multiple: 17.5x EV/EBITDA ({name})", result.stdout)
                self.assertNotIn("NYU Stern", result.stdout)

    def test_unknown_snapshot_sector_requires_an_explicit_multiple(self):
        result = self.run_cli("--sector", "Unknown Sector")
        self.assertEqual(result.returncode, 2)
        self.assertIn("Use NAME=MULTIPLE", result.stderr)
