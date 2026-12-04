# EV/EBITDA Sensitivity

An acquisition dashboard and Python CLI for exploring how the entry multiple and net debt affect implied equity value. In the illustrative **US Machinery** case, **16.22×** EBITDA of **$10m** gives **$162.20m** of enterprise value and **$152.20m** of implied equity value after **$10m** of net debt.

[Run locally](#run-locally) · [Watch the demo](#dashboard-demo) · [Research note (PDF)](research/ev-ebitda-sensitivity.pdf) · [Benchmark data](data/benchmarks.md) · [MIT license](LICENSE)

![US Machinery acquisition sensitivity. The grid crosses entry multiples from 14.22× to 18.22× with net debt of −$5m, $10m, or $25m. The highlighted base case at 16.22× and $10m in net debt gives $152.20m in implied equity value.](demo/machinery-sensitivity.png)

## Run locally

From the repository root, launch the dashboard with **Python 3.8+**. The dashboard and CLI work offline and use only the Python standard library.

```sh
python3 dashboard.py
```

Open the local URL printed in the terminal. The dashboard starts with the Machinery example. Edit the sector, EBITDA, net debt bridge, or scenario spacing, then download the grid as CSV. Use Ctrl+C to stop the server.

<details>
<summary>Build the native macOS launcher</summary>

On macOS 13 or later with Python 3.8+ and the Xcode Command Line Tools installed, run the build from the repository root.

```sh
bash macos/build.sh
```

Open **EV-EBITDA Dashboard.app** in the project folder. The launcher checks for a working interpreter in the project's `.venv`, the launch environment's `PATH`, and standard macOS locations. To choose a specific interpreter, pass its absolute path at build time.

```sh
EV_EBITDA_PYTHON="$(command -v python3)" bash macos/build.sh
```

For pyenv, get the path with `pyenv which python3`. For Conda, activate your environment before building.

</details>

## Dashboard demo

Select **14.22×** and **$25m** of net debt to see implied equity fall by **$35m** from the base case. The dashboard attributes $20m to the lower multiple and $15m to higher net debt. Enter **$150m** of target equity to solve for either **16.00×** at base net debt or **$12.20m** of net debt at the sector multiple. [Open the 23-second MP4](demo/machinery-walkthrough.mp4)

<details>
<summary>Play the walkthrough in the README</summary>

![Machinery dashboard walkthrough showing a scenario $35m below the base case, followed by the multiple and net debt implied by $150m of equity.](demo/machinery-walkthrough.gif)

</details>

## How the model works

- **Enterprise value = entry EV/EBITDA × EBITDA**
- **Implied equity value = enterprise value − net debt**

The illustrative Machinery bridge is **$30m** gross debt **− $22m** cash **+ $4m** accrued interest **− $2m** for a cash-like item, giving **$10m** of base net debt. The grid takes two 1.00× steps on each side of the benchmark and one $15m step on each side of base net debt. A net debt value of −$5m represents $5m in net cash.

The default **16.22×** comes from the **January 2026** snapshot of Aswath Damodaran’s US sector multiples for firms with positive EBITDA. It serves as the midpoint of the illustrative scenarios. [Benchmark source record](data/benchmarks.md)

## Reproduce the Machinery case

All monetary inputs and outputs are in USD millions. Supply positive EBITDA and nonnegative gross debt and cash. Repeat `--adjustment NAME=AMOUNT` to add signed items to the bridge. Use `--sector 'Software (System & Application)'` to select a benchmark from the snapshot by name. The CLI also accepts `--sector 'NAME=MULTIPLE'` and labels the multiple as user-supplied when the pair differs from the snapshot.

```sh
python3 sensitivity.py --ebitda 10 --gross-debt 30 --cash 22 \
  --adjustment 'Accrued interest=4' --adjustment 'Cash-like item=-2' \
  --multiple-step 1 --debt-step 15 --csv sensitivity.csv
```

| Entry EV/EBITDA | Enterprise value | Equity at −5 net debt | Equity at 10 net debt | Equity at 25 net debt |
| ---: | ---: | ---: | ---: | ---: |
| 14.22× | 142.20 | 147.20 | 132.20 | 117.20 |
| 15.22× | 152.20 | 157.20 | 142.20 | 127.20 |
| **16.22×** | **162.20** | 167.20 | **152.20** | 137.20 |
| 17.22× | 172.20 | 177.20 | 162.20 | 147.20 |
| 18.22× | 182.20 | 187.20 | 172.20 | 157.20 |

## Research and validation

The note compares Advertising, Machinery, and Software (System & Application) with EBITDA and the debt bridge held fixed. Base implied equity is **$110.00m**, **$152.20m**, and **$234.80m**, respectively. Within each grid, implied equity spans **$70m**. The note also shows that a **1.00×** increase in the entry multiple offsets **$10m** of additional net debt at $10m of EBITDA. [From Enterprise Value to Equity Value (PDF)](research/ev-ebitda-sensitivity.pdf)

The replication checks **405 cells across 27 scenarios** with independent rational arithmetic and compares CLI and dashboard CSV exports byte for byte.

```sh
python3 -m unittest -v
python3 research/replicate.py
```

To rebuild the figures and the PDF, install the separate research dependencies.

```sh
python3 -m pip install -r research/requirements.txt
python3 research/build.py
```

## License

[MIT](LICENSE)
