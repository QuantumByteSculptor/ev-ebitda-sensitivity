"""Build the two-page EV/EBITDA research note from independently verified exports."""

from pathlib import Path
from tempfile import TemporaryDirectory

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle

from paper_style import ResearchPaper
from replicate import BENCHMARKS, study


OUTPUT = Path(__file__).with_name("ev-ebitda-sensitivity.pdf")
REPO = "https://github.com/QuantumByteSculptor/ev-ebitda-sensitivity"
SOURCE = "https://pages.stern.nyu.edu/adamodar/New_Home_Page/datafile/vebitda.html"
TITLE = "From Enterprise Value to Equity Value"


def plot_grid(grid, path):
    with plt.rc_context({"font.family": "STIXGeneral", "font.size": 13}):
        fig, ax = plt.subplots(figsize=(8, 2.8), layout="constrained")
        values = [list(map(float, row)) for row in grid.equity]
        ax.imshow(values, cmap="Greys", vmin=100, vmax=245, aspect="auto")
        ax.set_xticks(range(3), [f"{debt:+.0f}".replace("+", "").replace("-", "−") for debt in grid.debts])
        ax.set_yticks(range(5), [f"{multiple:.2f}×" for multiple in grid.multiples])
        ax.xaxis.tick_top()
        ax.xaxis.set_label_position("top")
        ax.set_xlabel("Net debt (USDm)", labelpad=8)
        ax.set_ylabel("Entry EV/EBITDA")
        ax.tick_params(length=0, pad=5)
        for row_index, row in enumerate(grid.equity):
            for col_index, amount in enumerate(row):
                is_center = (row_index, col_index) == (2, 1)
                ax.text(col_index, row_index, f"{amount:.2f}", ha="center", va="center",
                        color="#161616", fontweight="bold" if is_center else "normal")
        ax.set_xticks([.5, 1.5], minor=True)
        ax.set_yticks([.5, 1.5, 2.5, 3.5], minor=True)
        ax.grid(which="minor", color="white", linewidth=1)
        ax.tick_params(which="minor", length=0)
        ax.add_patch(Rectangle((.5, 1.5), 1, 1, linewidth=1.5, edgecolor="#161616", facecolor="none"))
        ax.spines[:].set_visible(False)
        fig.savefig(path, dpi=260)
        plt.close(fig)


def plot_boundaries(equal, stress, path):
    with plt.rc_context({"font.family": "STIXGeneral", "font.size": 11.5}):
        fig, (left, right) = plt.subplots(1, 2, figsize=(8, 2.55), layout="constrained")
        for ax in (left, right):
            ax.grid(axis="y", color="#e2e2e2", linewidth=.7)
            ax.set_axisbelow(True)
            ax.spines[["top", "right"]].set_visible(False)
            ax.set_xlabel("Entry EV/EBITDA (×)")
        multiples = list(map(float, equal.multiples))
        equal_debts = [10 * multiple - float(equal.center) for multiple in multiples]
        left.plot(multiples, equal_debts, color="#242424", linewidth=1.6)
        left.scatter(multiples[1:4], list(map(float, equal.debts)), color="#141414", zorder=3)
        left.set_xticks(multiples, [f"{value:.2f}" for value in multiples])
        left.set_ylabel("Net debt (USDm)")
        left.set_title("Combinations that preserve USD 152.20m", loc="left", fontweight="bold")

        equity = [float(row[1]) for row in stress.equity]
        right.axhline(0, color="#777", linewidth=.8)
        right.axvline(15, color="#666", linewidth=.9, linestyle="--")
        right.plot(multiples, equity, "o-", color="#242424", linewidth=1.6, markersize=4)
        right.set_xticks([15, 16, 17, 18])
        right.set_ylabel("Implied equity value (USDm)")
        right.set_title("Residual with USD 150m of net debt", loc="left", fontweight="bold")
        right.annotate("15.00×", xy=(15, 0), xytext=(15.25, -5), fontsize=10)
        fig.savefig(path, dpi=260)
        plt.close(fig)


def write_paper(sectors, equal, stress, verified, grid_chart, boundary_chart):
    base = sectors["Machinery"]
    note = ResearchPaper(TITLE, "Paul Nuyttens", "P. Nuyttens")
    note.set_subject("Entry EV/EBITDA, net debt and implied acquisition equity value")
    note.start_section_page()
    note.title_block(REPO, title=f"{TITLE}\nEntry EV/EBITDA and Net Debt")
    note.heading("Abstract")
    note.paragraph(
        "We vary the entry EV/EBITDA multiple and target net debt for an illustrative acquisition. "
        f"At USD 10m of EBITDA, a one-turn increase in the multiple offsets USD 10m of additional net debt. "
        f"The Machinery-centered grid spans USD {base.minimum:.2f}m to USD {base.maximum:.2f}m. "
        "We isolate the effect of changing the sector benchmark and locate the zero-residual threshold "
        "in a high-debt scenario."
    )
    note.heading("1. Data and methods")
    note.paragraph(
        f"The January 2026 [NYU Stern US sector snapshot]({SOURCE}) [1] supplies the EV/EBITDA inputs for "
        "positive-EBITDA firms: Advertising (12.00×), Machinery (16.22×) and Software "
        "(System & Application, 24.48×). Machinery centers the main experiment. "
        "All target inputs and debt adjustments are illustrative.",
        markdown=True,
    )
    note.paragraph(
        "Let B denote target EBITDA, m the entry multiple and D net debt, all monetary amounts in USDm. "
        "The net debt bridge adds signed adjustments to gross debt less cash. "
        "In the worked case, B = 10 and D = 30 − 22 + 4 − 2 = 10. "
        "The +4 is illustrative accrued interest and the −2 is an illustrative cash-like item.",
    )
    note.paragraph("Enterprise value = m × B        Implied equity value Q = m × B − D", align="C")
    note.heading("2. Worked sensitivity grid")
    note.figure(
        grid_chart,
        "Figure 1. Implied equity value in USDm. Rows are spaced one multiple turn apart. Columns "
        "are spaced USD 15m apart. The outlined cell is the Machinery benchmark with the base net debt bridge."
    )
    net_cash_center = base.equity[2][0]
    note.paragraph(
        f"The base enterprise value is USD 162.20m and the base equity residual is USD {base.center:.2f}m. "
        f"At the same multiple, USD 5m of net cash raises the residual to USD {net_cash_center:.2f}m. "
        f"The USD {base.maximum - base.minimum:.0f}m corner-to-corner spread consists of USD 40m from "
        "the four-turn multiple range and USD 30m from the net debt range."
    )

    note.start_section_page()
    note.heading("3. Matched offsets and the zero-residual threshold")
    note.paragraph(
        "At fixed EBITDA, the exact change is ΔQ = BΔm − ΔD. Holding Q constant therefore "
        "requires ΔD = BΔm. With USD 10m of EBITDA, a USD 15m debt step offsets 1.50 turns. "
        "The equal-value test uses USD 10m debt steps so that three tested cells lie on the same line."
    )
    note.figure(
        boundary_chart,
        f"Figure 2. Left, the three marked grid points each give USD {equal.center:.2f}m. Right, the "
        f"USD 150m debt case moves from −USD {abs(stress.equity[0][1]):.2f}m at 14.22× to "
        f"+USD {stress.equity[1][1]:.2f}m at 15.22×. The exact zero lies between those sampled rows at 15.00×."
    )
    note.heading("4. Controlled benchmark comparison")
    rows = [("US sector", "Benchmark", "Base equity", "Grid low", "Grid high")]
    rows.extend((sector, BENCHMARKS[sector] + "×", f"{grid.center:.2f}",
                 f"{grid.minimum:.2f}", f"{grid.maximum:.2f}") for sector, grid in sectors.items())
    note.results_table(rows, col_widths=(43, 13, 16, 14, 14))
    note.caption("Table 1. Equity values in USDm. Target EBITDA, net debt and step sizes are fixed across runs.")
    note.paragraph(
        "Switching from Advertising to Machinery adds USD 42.20m to every cell. Switching from "
        "Machinery to Software adds USD 82.60m. Each grid retains a USD 70m span because the offsets "
        "around the benchmark and the debt scenarios are identical."
    )
    note.heading("5. Verification and limitations")
    note.paragraph(
        f"Across {verified} combinations of three sectors, three EBITDA levels and three debt bridges, "
        f"all {verified * 15} cells matched independent rational arithmetic. The terminal and native dashboard "
        "produced byte-identical CSVs. EBITDA values are USD 4.75m, USD 10m and USD 31.10m. Net debt "
        "is −USD 13.25m, USD 10m and USD 162.20m. The last case reaches exactly zero at the Machinery "
        "benchmark and USD 10m of EBITDA."
    )
    note.paragraph(
        "The three sector rows supply reference inputs for a single snapshot. The grid measures "
        "the mechanical effect of changing assumptions. Transaction pricing, fair value and distressed "
        "recovery require evidence and assumptions beyond this bridge."
    )
    note.heading("References and reproducibility")
    note.paragraph(
        f"Run python3 -m unittest -v and python3 [research/replicate.py]({REPO}/blob/main/research/replicate.py) "
        f"from the [repository root]({REPO}). To regenerate the note, install "
        f"[research/requirements.txt]({REPO}/blob/main/research/requirements.txt) and run python3 "
        f"[research/build.py]({REPO}/blob/main/research/build.py).",
        size=10,
        markdown=True,
    )
    note.source("[1] Aswath Damodaran, NYU Stern — Enterprise Value Multiples by Sector (US), January 2026", SOURCE)
    note.source("[2] EV/EBITDA sensitivity — source record, scenario code and replication commands", REPO)
    note.output(OUTPUT)


def main():
    sectors, equal, stress, verified = study()
    with TemporaryDirectory() as directory:
        grid_chart = Path(directory) / "grid.png"
        boundary_chart = Path(directory) / "boundaries.png"
        plot_grid(sectors["Machinery"], grid_chart)
        plot_boundaries(equal, stress, boundary_chart)
        write_paper(sectors, equal, stress, verified, grid_chart, boundary_chart)
    print(OUTPUT)


if __name__ == "__main__":
    main()
