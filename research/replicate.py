"""Reproduce the research note's scenario grids using the terminal and dashboard entry points."""

import csv
import io
import json
import subprocess
import sys
import tempfile
from dataclasses import dataclass
from decimal import Decimal
from fractions import Fraction
from itertools import product
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
BENCHMARKS = {"Advertising": "12.00", "Machinery": "16.22",
              "Software (System & Application)": "24.48"}


@dataclass(frozen=True)
class Case:
    sector: str = "Machinery"
    ebitda: str = "10"
    gross_debt: str = "30"
    cash: str = "22"
    adjustments: tuple = (("Accrued interest", "4"), ("Cash-like item", "-2"))
    multiple_step: str = "1"
    debt_step: str = "15"


@dataclass(frozen=True)
class Grid:
    debts: tuple
    multiples: tuple
    equity: tuple

    @property
    def center(self):
        return self.equity[2][1]

    @property
    def minimum(self):
        return min(map(min, self.equity))

    @property
    def maximum(self):
        return max(map(max, self.equity))


def run_case(case, filepath):
    benchmark = BENCHMARKS[case.sector]
    command = [sys.executable, "sensitivity.py",
               "--sector", f"{case.sector}={benchmark}", "--ebitda", case.ebitda,
               "--gross-debt", case.gross_debt, "--cash", case.cash,
               "--multiple-step", case.multiple_step, "--debt-step", case.debt_step,
               "--csv", str(filepath)]
    for name, amount in case.adjustments:
        command.extend(("--adjustment", f"{name}={amount}"))
    subprocess.run(command, cwd=ROOT, check=True, stdout=subprocess.DEVNULL)
    csv_bytes = filepath.read_bytes()
    header, *rows = csv.reader(io.StringIO(csv_bytes.decode()))
    grid = Grid(
        tuple(Decimal(cell.partition("=")[2]) for cell in header[1:]),
        tuple(Decimal(row[0]) for row in rows),
        tuple(tuple(map(Decimal, row[1:])) for row in rows),
    )

    # Check the result using rational arithmetic independently of the tool.
    net_debt = Fraction(case.gross_debt) - Fraction(case.cash)
    net_debt += sum(Fraction(amount) for _, amount in case.adjustments)
    debts = tuple(net_debt + offset * Fraction(case.debt_step) for offset in range(-1, 2))
    multiples = tuple(Fraction(benchmark) + offset * Fraction(case.multiple_step)
                      for offset in range(-2, 3))
    expected = tuple(tuple(multiple * Fraction(case.ebitda) - debt for debt in debts)
                     for multiple in multiples)
    if (grid.debts, grid.multiples, grid.equity) != (debts, multiples, expected):
        raise ValueError(f"CSV grid failed the independent arithmetic check for {case!r}")

    scenario = {
        "sector": case.sector, "ebitda": case.ebitda, "grossDebt": case.gross_debt,
        "cash": case.cash, "adjustments": [amount for _, amount in case.adjustments],
        "multipleStep": case.multiple_step, "debtStep": case.debt_step,
    }
    request = json.dumps({"path": "/api/csv", "scenario": scenario})
    response = subprocess.run([sys.executable, "dashboard.py", "--native-request"],
                              cwd=ROOT, check=True, input=request, text=True, capture_output=True)
    if json.loads(response.stdout)["result"].encode() != csv_bytes:
        raise ValueError(f"Terminal and dashboard CSV exports differ for {case!r}")
    return grid


def study():
    with tempfile.TemporaryDirectory() as directory:
        path = Path(directory) / "sensitivity.csv"
        sectors = {}
        debt_bridges = (
            {},
            {"gross_debt": "3", "cash": "15", "adjustments": (("Cash-like item", "-1.25"),)},
            {"gross_debt": "164.70", "cash": "2.50", "adjustments": ()},
        )
        verified = 0
        for sector, ebitda, debt_bridge in product(BENCHMARKS, ("10", "4.75", "31.1"), debt_bridges):
            multiple_step, debt_step = ("1", "15") if ebitda == "10" else ("0.375", "6.25")
            grid = run_case(Case(sector=sector, ebitda=ebitda, multiple_step=multiple_step,
                                 debt_step=debt_step, **debt_bridge), path)
            verified += 1
            if ebitda == "10" and not debt_bridge:
                sectors[sector] = grid
        equal_equity = run_case(Case(debt_step="10"), path)
        stress = run_case(Case(gross_debt="150", cash="0", adjustments=()), path)
        return sectors, equal_equity, stress, verified


if __name__ == "__main__":
    sectors, _, _, verified = study()
    print(f"Verified {verified} scenarios ({verified * 15} cells) plus the offset and stress cases.")
    for sector, grid in sectors.items():
        print(f"{sector}: {grid.center:.2f} USDm (range {grid.minimum:.2f}–{grid.maximum:.2f})")
