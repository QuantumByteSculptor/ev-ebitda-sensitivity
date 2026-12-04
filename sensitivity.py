"""Show how entry EV/EBITDA and net debt affect implied equity value."""

import argparse
import csv
from decimal import Decimal, DecimalException
from pathlib import Path


SECTORS = {
    "Machinery": Decimal("16.22"),
    "Software (System & Application)": Decimal("24.48"),
    "Advertising": Decimal("12.00"),
}
DEFAULT_SECTOR = ("Machinery", SECTORS["Machinery"])
SNAPSHOT_DATE = "January 2026"
SOURCE_URL = "https://pages.stern.nyu.edu/adamodar/New_Home_Page/datafile/vebitda.html"


def enterprise_value(multiple, ebitda):
    return multiple * ebitda


def equity_value(ev, net_debt):
    return ev - net_debt


def calculate_net_debt(gross_debt, cash, adjustments):
    return gross_debt - cash + sum(adjustments)


def sensitivity_grid(ebitda, benchmark, base_net_debt, multiple_step, debt_step):
    multiples = [benchmark + offset * multiple_step for offset in range(-2, 3)]
    net_debts = [base_net_debt + offset * debt_step for offset in range(-1, 2)]
    if len(set(multiples)) != 5 or len(set(net_debts)) != 3:
        raise ValueError("scenario steps are too small to produce distinct values")
    rows = []
    for multiple in multiples:
        ev = enterprise_value(multiple, ebitda)
        rows.append([format(multiple, "f")] + [
            format(equity_value(ev, net_debt), "f") for net_debt in net_debts
        ])
    return [format(net_debt, "f") for net_debt in net_debts], rows


def write_csv(output, debt_labels, rows):
    writer = csv.writer(output)
    writer.writerow(["entry_ev_ebitda"] + [
        f"net_debt_usdm={label}" for label in debt_labels
    ])
    writer.writerows(rows)


def decimal_input(value):
    try:
        number = Decimal(value)
    except DecimalException:
        raise argparse.ArgumentTypeError("expected a decimal number") from None
    if not number.is_finite():
        raise argparse.ArgumentTypeError("expected a finite number")
    return number


def adjustment_input(value):
    name, separator, amount = value.partition("=")
    if not separator or not name.strip() or not name.isprintable():
        raise argparse.ArgumentTypeError("expected a single-line NAME=AMOUNT")
    return name.strip(), decimal_input(amount)


def sector_input(value):
    name, separator, multiple = value.partition("=")
    if not name.strip() or not name.isprintable():
        raise argparse.ArgumentTypeError("expected a sector name or NAME=MULTIPLE")
    name = name.strip()
    if not separator:
        if name not in SECTORS:
            raise argparse.ArgumentTypeError(
                f"unknown snapshot sector {name!r}. Use NAME=MULTIPLE to supply a custom multiple"
            )
        return name, SECTORS[name]
    benchmark = decimal_input(multiple)
    if benchmark <= 0:
        raise argparse.ArgumentTypeError("the sector multiple must be positive")
    return name, benchmark


def print_table(header, rows):
    widths = [max(map(len, column)) for column in zip(header, *rows)]
    for row in (header, *rows):
        print(" | ".join(cell.rjust(width) for cell, width in zip(row, widths)))


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ebitda", type=decimal_input, required=True,
                        help="positive target EBITDA in USD millions")
    parser.add_argument("--gross-debt", type=decimal_input, required=True,
                        help="illustrative gross debt in USD millions")
    parser.add_argument("--cash", type=decimal_input, required=True,
                        help="illustrative cash in USD millions, entered as a positive amount or zero")
    parser.add_argument("--adjustment", type=adjustment_input, action="append",
                        default=[], metavar="NAME=AMOUNT",
                        help="illustrative signed adjustment in USD millions, repeatable")
    parser.add_argument("--sector", type=sector_input, default=DEFAULT_SECTOR,
                        metavar="NAME[=MULTIPLE]",
                        help=f"snapshot sector ({', '.join(SECTORS)}) or NAME=MULTIPLE "
                             f"(default: {DEFAULT_SECTOR[0]}={DEFAULT_SECTOR[1]:f})")
    parser.add_argument("--multiple-step", type=decimal_input, default=Decimal("1"),
                        help="spacing for two rows on each side of the benchmark (default: 1)")
    parser.add_argument("--debt-step", type=decimal_input, default=Decimal("15"),
                        help="spacing for one column on each side of base net debt (default: 15 USDm)")
    parser.add_argument("--csv", type=Path, help="write the sensitivity table to this CSV path")
    args = parser.parse_args(argv)
    sector, benchmark = args.sector

    if args.ebitda <= 0:
        parser.error("--ebitda must be positive")
    if args.gross_debt < 0 or args.cash < 0:
        parser.error("--gross-debt and --cash must be nonnegative")
    if not 0 < args.multiple_step < benchmark / 2:
        parser.error("--multiple-step must be positive and smaller than half the benchmark")
    if args.debt_step <= 0:
        parser.error("--debt-step must be positive")

    adjustments = args.adjustment or [("Other adjustments", Decimal("0"))]
    try:
        base_net_debt = calculate_net_debt(
            args.gross_debt, args.cash, (amount for _, amount in adjustments)
        )
        debt_labels, rows = sensitivity_grid(
            args.ebitda, benchmark, base_net_debt, args.multiple_step, args.debt_step
        )
    except DecimalException:
        parser.error("input magnitudes exceed the supported decimal range")
    except ValueError as error:
        parser.error(str(error))

    if args.csv:
        try:
            with args.csv.open("w", encoding="utf-8", newline="") as output:
                write_csv(output, debt_labels, rows)
        except OSError as error:
            parser.exit(1, f"Could not write CSV: {error}\n")

    if SECTORS.get(sector) == benchmark:
        print(f"Sector benchmark: {benchmark:f}x EV/EBITDA, US {sector} (positive-EBITDA firms)")
        print(f"Source: Aswath Damodaran, NYU Stern, {SNAPSHOT_DATE} snapshot")
        print(SOURCE_URL)
    else:
        print(f"User-supplied entry multiple: {benchmark:f}x EV/EBITDA ({sector})")
    print(f"Target EBITDA (illustrative): {args.ebitda:f} USDm")
    print("\nNet debt bridge (USDm)")
    print(f"  Gross debt (illustrative): {args.gross_debt:+f}")
    print(f"  Cash deduction (illustrative): {-args.cash:+f}")
    for name, amount in adjustments:
        print(f"  {name} (illustrative): {amount:+f}")
    print(f"  Base net debt (illustrative): {base_net_debt:f}")
    print("\nImplied equity value (USDm) by entry EV/EBITDA and net debt (USDm)")
    print_table(["Entry EV/EBITDA", *debt_labels], [
        [f"{multiple}x", *values] for multiple, *values in rows
    ])
    if args.csv:
        print(f"\nCSV written to {args.csv}")


if __name__ == "__main__":
    main()
