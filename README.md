# EV/EBITDA acquisition sensitivity

This command-line tool shows how an acquisition's implied equity value changes
with the entry EV/EBITDA multiple and net debt. The grid illustrates the
arithmetic under specified assumptions and makes no claim about fair value.

## Benchmark

The static **January 2026** snapshot uses **16.22×** for **US Machinery**,
from the EV/EBITDA column for firms with positive EBITDA in Aswath Damodaran's
US sector table. The tool displays the source and snapshot date at runtime and
works offline. [NYU Stern sector multiples](https://pages.stern.nyu.edu/adamodar/New_Home_Page/datafile/vebitda.html)

The [benchmark source record](data/benchmarks.md) lists the original table
entries for Machinery, Software (System & Application), and the former
Advertising default.

## Run the worked example

Use Python 3.8 or later. All monetary inputs and outputs are in USD millions.
The tool uses only the Python standard library.

```sh
python3 sensitivity.py --ebitda 10 --gross-debt 30 --cash 22 \
  --adjustment 'Accrued interest=4' --adjustment 'Cash-like item=-2' \
  --multiple-step 1 --debt-step 15 --csv sensitivity.csv
```

Enter target EBITDA as a positive amount. Enter gross debt and cash as
nonnegative balances. The bridge subtracts cash. Each repeatable
`--adjustment NAME=AMOUNT` adds a signed amount to net debt. With no
adjustments supplied, the bridge shows an illustrative zero adjustment.

The five multiple rows span two steps below and above the 16.22× benchmark.
The three net debt columns span one step below and above the bridge total.
The default steps are 1.00× and USD 15 million. The two step options change
the ranges while preserving their centers. With `--csv`, the tool exports
the same grid with numeric values in the body and net debt scenarios in the
column headers.

Use `--sector 'NAME=MULTIPLE'` with the exact row name and the EV/EBITDA
multiple from the same US positive-EBITDA snapshot. This command selects
Software (System & Application).

```sh
python3 sensitivity.py --ebitda 10 --gross-debt 30 --cash 22 --sector 'Software (System & Application)=24.48'
```

### Net debt bridge

| Bridge item | Signed contribution (USDm) | Running balance (USDm) |
|---|---:|---:|
| Gross debt (illustrative) | +30 | 30 |
| Cash deduction (illustrative) | −22 | 8 |
| Accrued interest (illustrative) | +4 | 12 |
| Cash-like item (illustrative) | −2 | 10 |
| Base net debt (illustrative) | | 10 |

The column scenarios are `10 − 15 = −5`, `10`, and `10 + 15 = 25`.
The −5 scenario represents USD 5 million of net cash.

### Reconcile every cell

With illustrative EBITDA of USD 10 million, enterprise value (EV) equals
the multiple times 10. Each equity value equals the resulting EV minus
the net debt at the top of its column. All values in the calculation
columns are in USD millions.

| Entry EV/EBITDA | Enterprise value | Equity at −5 net debt | Equity at 10 net debt | Equity at 25 net debt |
|---:|---:|---:|---:|---:|
| 14.22× | 14.22 × 10 = 142.20 | 142.20 − (−5) = 147.20 | 142.20 − 10 = 132.20 | 142.20 − 25 = 117.20 |
| 15.22× | 15.22 × 10 = 152.20 | 152.20 − (−5) = 157.20 | 152.20 − 10 = 142.20 | 152.20 − 25 = 127.20 |
| 16.22× | 16.22 × 10 = 162.20 | 162.20 − (−5) = 167.20 | 162.20 − 10 = 152.20 | 162.20 − 25 = 137.20 |
| 17.22× | 17.22 × 10 = 172.20 | 172.20 − (−5) = 177.20 | 172.20 − 10 = 162.20 | 172.20 − 25 = 147.20 |
| 18.22× | 18.22 × 10 = 182.20 | 182.20 − (−5) = 187.20 | 182.20 − 10 = 172.20 | 182.20 − 25 = 157.20 |

## Tests

```sh
python3 -m unittest -v
```

## Local dashboard

On macOS 13 or later with Python 3.8 or later and the Xcode Command Line
Tools installed, build the launcher from the project directory.

```sh
bash macos/build.sh
```

Double-click the resulting **EV-EBITDA Dashboard.app** in the project folder.
The launcher checks that its Python interpreter can run. It looks in the
project's `.venv`, the launch environment's `PATH`, and standard macOS
installation locations.

To select an interpreter explicitly, pass its absolute path at build time.
For pyenv, use `pyenv which python3`. With a Conda environment activated,
use `command -v python3`.

```sh
EV_EBITDA_PYTHON="$(command -v python3)" bash macos/build.sh
```

You can also run the dashboard in your browser from the project directory.

```sh
python3 dashboard.py
```

Open the printed local URL. The dashboard loads the worked example and lets
you edit the EBITDA, net debt bridge, sector and scenario spacing, then download
the resulting grid as CSV. Select a grid cell to see the separate effects of
the multiple and net debt changes on equity relative to the base case. For
example, 14.22× at USD 25m net debt gives USD 35m less equity than the base
case, comprising USD 20m from the lower multiple and USD 15m from higher debt.

Enter an illustrative equity amount to see the multiple implied at base net
debt and the net debt implied at the sector multiple. In the worked example,
USD 150m of equity implies 16.00× at base net debt or USD 12.20m of net debt
at 16.22×. The dashboard marks multiples rounded to six decimal places and
flags nonpositive multiples. Clear the equity amount to hide this analysis.
The CSV continues to contain the sensitivity grid.

Press Ctrl+C in the terminal to stop the server when launched this way.

## Research note

[From Enterprise Value to Equity Value](research/ev-ebitda-sensitivity.pdf)
uses the January 2026 NYU Stern benchmarks as scenario inputs for the
same illustrative acquisition.

- With USD 10m of EBITDA, a 1.00× higher entry multiple offsets USD 10m
  of additional net debt. The combinations 15.22× with zero net debt,
  16.22× with USD 10m of net debt, and 17.22× with USD 20m of net debt
  each give USD 152.20m of implied equity value.
- Holding the target and bridge fixed, base implied equity is USD 110.00m
  for Advertising, USD 152.20m for Machinery, and USD 234.80m for Software
  (System & Application). The range within each grid is USD 70m.
- At USD 150m of net debt and USD 10m of EBITDA, the implied equity residual
  crosses zero at 15.00×. The threshold follows from the assumed bridge.

The replication compares 405 cells across 27 scenarios with independent
rational arithmetic and checks that terminal and dashboard CSV exports match
byte for byte. Run it with the standard library.

```sh
python3 research/replicate.py
```

To rebuild the figures and the PDF, install the separate research dependencies.

```sh
python3 -m pip install -r research/requirements.txt
python3 research/build.py
```
