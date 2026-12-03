"""Serve the sensitivity dashboard on the local machine."""

import argparse
import io
import json
import sys
from decimal import Decimal, localcontext
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from sensitivity import (
    DEFAULT_SECTOR,
    SNAPSHOT_DATE,
    SOURCE_URL,
    calculate_net_debt,
    enterprise_value,
    sensitivity_grid,
    write_csv,
)


ASSETS = Path(__file__).with_name("dashboard")
SECTORS = {
    DEFAULT_SECTOR[0]: DEFAULT_SECTOR[1],
    "Software (System & Application)": Decimal("24.48"),
    "Advertising": Decimal("12.00"),
}
FILES = {
    "/": ("index.html", "text/html"),
    "/dashboard.css": ("dashboard.css", "text/css"),
    "/dashboard.js": ("dashboard.js", "text/javascript"),
    "/icon.png": ("icon.png", "image/png"),
}


def parse_amount(inputs, key, label):
    try:
        value = Decimal(str(inputs[key]))
    except (KeyError, ArithmeticError, ValueError):
        raise ValueError(f"{label} must be a number.") from None
    if not value.is_finite() or not -(10**12) <= value <= 10**12 or value.as_tuple().exponent < -12:
        raise ValueError(f"{label} must be within ±1 trillion and use at most 12 decimal places.")
    return value


def solve_target(inputs, ebitda, base_net_debt, base_ev):
    if inputs.get("equityTarget") in ("", None):
        return None
    try:
        target = parse_amount(inputs, "equityTarget", "Equity amount")
    except ValueError as error:
        return {"error": str(error)}
    with localcontext() as context:
        context.prec = 60
        required_ev = target + base_net_debt
        multiple = format(required_ev / ebitda, ".6f")
        return {
            "multiple": "0" if Decimal(multiple).is_zero() else multiple,
            "rounded": Decimal(multiple) * ebitda != required_ev,
            "positiveMultiple": required_ev > 0,
            "netDebt": format(base_ev - target, "f"),
        }


def calculate(inputs):
    if not isinstance(inputs, dict):
        raise ValueError("Expected scenario inputs.")
    sector = inputs.get("sector")
    if not isinstance(sector, str) or sector not in SECTORS:
        raise ValueError("Select a sector from the snapshot.")
    benchmark = SECTORS[sector]
    ebitda = parse_amount(inputs, "ebitda", "Target EBITDA")
    gross_debt = parse_amount(inputs, "grossDebt", "Gross debt")
    cash = parse_amount(inputs, "cash", "Cash")
    multiple_step = parse_amount(inputs, "multipleStep", "Multiple step")
    debt_step = parse_amount(inputs, "debtStep", "Net debt step")
    adjustments = inputs.get("adjustments")
    if not isinstance(adjustments, list) or len(adjustments) > 25:
        raise ValueError("Enter up to 25 illustrative adjustments.")
    adjustments = [
        parse_amount({"amount": amount}, "amount", f"Adjustment {index}")
        for index, amount in enumerate(adjustments, 1)
    ]
    if ebitda <= 0 or gross_debt < 0 or cash < 0:
        raise ValueError("Enter positive EBITDA and nonnegative gross debt and cash.")
    if not 0 < multiple_step < benchmark / 2:
        raise ValueError("The multiple step must be positive and smaller than half the benchmark.")
    if debt_step <= 0:
        raise ValueError("The net debt step must be positive.")
    base_net_debt = calculate_net_debt(gross_debt, cash, adjustments)
    base_ev = enterprise_value(benchmark, ebitda)
    debts, rows = sensitivity_grid(ebitda, benchmark, base_net_debt, multiple_step, debt_step)
    multiple_effects = [enterprise_value(Decimal(row[0]), ebitda) - base_ev for row in rows]
    debt_effects = [base_net_debt - Decimal(debt) for debt in debts]
    return {
        "benchmark": format(benchmark, "f"),
        "enterpriseValue": format(base_ev, "f"),
        "debts": debts,
        "rows": rows,
        "multipleEffects": [format(value, "f") for value in multiple_effects],
        "debtEffects": [format(value, "f") for value in debt_effects],
        "equityChanges": [[format(multiple + debt, "f") for debt in debt_effects]
                          for multiple in multiple_effects],
        "target": solve_target(inputs, ebitda, base_net_debt, base_ev),
    }


def benchmark_snapshot():
    return {
        "sectors": list(SECTORS),
        "defaultSector": DEFAULT_SECTOR[0],
        "date": SNAPSHOT_DATE,
        "source": SOURCE_URL,
    }


def csv_content(result):
    output = io.StringIO(newline="")
    write_csv(output, result["debts"], result["rows"])
    return output.getvalue()


def native_request():
    try:
        request = json.load(sys.stdin)
        path = request["path"]
        if path == "/api/benchmark":
            result = benchmark_snapshot()
        elif path == "/api/grid":
            result = calculate(request["scenario"])
        elif path == "/api/csv":
            result = csv_content(calculate(request["scenario"]))
        else:
            raise ValueError("Unknown dashboard request.")
        json.dump({"result": result}, sys.stdout)
    except (ValueError, KeyError, TypeError) as error:
        json.dump({"error": str(error)}, sys.stdout)


class DashboardHandler(BaseHTTPRequestHandler):
    def respond(self, content, media_type, status=200, filename=None):
        self.send_response(status)
        self.send_header("Content-Type", media_type)
        self.send_header("Content-Length", str(len(content)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Content-Security-Policy", "default-src 'self'; frame-ancestors 'none'")
        if filename:
            self.send_header("Content-Disposition", f'attachment; filename="{filename}"')
        self.end_headers()
        self.wfile.write(content)

    def respond_json(self, payload, status=200):
        self.respond(json.dumps(payload).encode("utf-8"), "application/json", status)

    @property
    def expected_host(self):
        return f"127.0.0.1:{self.server.server_port}"

    def do_GET(self):
        if self.headers.get("Host") != self.expected_host:
            self.send_error(403)
        elif self.path == "/api/benchmark":
            self.respond_json(benchmark_snapshot())
        elif self.path in FILES:
            filename, media_type = FILES[self.path]
            self.respond((ASSETS / filename).read_bytes(), media_type)
        else:
            self.send_error(404)

    def do_POST(self):
        if (self.headers.get("Host") != self.expected_host
                or self.headers.get("Origin") != f"http://{self.expected_host}"):
            self.send_error(403)
            return
        if self.path not in ("/api/grid", "/api/csv"):
            self.send_error(404)
            return
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if self.headers.get_content_type() != "application/json" or not 0 < length <= 8192:
                raise ValueError("Expected a JSON scenario within 8 KB.")
            result = calculate(json.loads(self.rfile.read(length)))
        except ValueError as error:
            self.respond_json({"error": str(error)}, 400)
            return
        if self.path == "/api/grid":
            self.respond_json(result)
            return
        self.respond(csv_content(result).encode("utf-8"), "text/csv", filename="sensitivity.csv")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=0, help="Local port, picked automatically by default")
    parser.add_argument("--native-request", action="store_true", help=argparse.SUPPRESS)
    args = parser.parse_args()
    if args.native_request:
        native_request()
        return
    with ThreadingHTTPServer(("127.0.0.1", args.port), DashboardHandler) as server:
        print(f"http://127.0.0.1:{server.server_port}/", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()
