# EV/EBITDA acquisition sensitivity

This command-line tool shows how an acquisition's implied equity value changes
with the entry EV/EBITDA multiple and net debt. The grid illustrates the
arithmetic under specified assumptions and makes no claim about fair value.

## Benchmark

The static **January 2026** snapshot uses **12.00×** for **US Advertising**,
from the EV/EBITDA column for firms with positive EBITDA in Aswath Damodaran's
US sector table. The tool displays the source and snapshot date at runtime and
works offline. [NYU Stern sector multiples](https://pages.stern.nyu.edu/adamodar/New_Home_Page/datafile/vebitda.html)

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

The five multiple rows span two steps below and above the 12.00× benchmark.
The three net debt columns span one step below and above the bridge total.
The default steps are 1.00× and USD 15 million. The two step options change
the ranges while preserving their centers. With `--csv`, the tool exports
the same grid with numeric values in the body and net debt scenarios in the
column headers.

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
| 10.00× | 10 × 10 = 100 | 100 − (−5) = 105 | 100 − 10 = 90 | 100 − 25 = 75 |
| 11.00× | 11 × 10 = 110 | 110 − (−5) = 115 | 110 − 10 = 100 | 110 − 25 = 85 |
| 12.00× | 12 × 10 = 120 | 120 − (−5) = 125 | 120 − 10 = 110 | 120 − 25 = 95 |
| 13.00× | 13 × 10 = 130 | 130 − (−5) = 135 | 130 − 10 = 120 | 130 − 25 = 105 |
| 14.00× | 14 × 10 = 140 | 140 − (−5) = 145 | 140 − 10 = 130 | 140 − 25 = 115 |

## Tests

```sh
python3 -m unittest -v
```
