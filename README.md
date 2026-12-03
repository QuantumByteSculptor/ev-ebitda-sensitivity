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
