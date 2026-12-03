"use strict";

const byId = (id) => document.getElementById(id);
const form = byId("inputs");
const adjustments = byId("adjustments");
const grid = byId("grid");
const download = byId("download");
const status = byId("status");
const addAdjustment = byId("add-adjustment");
const nativeDashboard = window.webkit?.messageHandlers?.dashboard;
const inputs = ["sector", "ebitda", "grossDebt", "cash", "multipleStep", "debtStep", "equityTarget"];
let nextAdjustment = 0;
let currentRequest;
let lastScenario;
let selectedCell = [2, 1];

function addLine(name, amount) {
  const line = byId("adjustment-template").content.firstElementChild.cloneNode(true);
  const input = line.querySelector("input");
  input.id = `adjustment-${++nextAdjustment}`;
  input.value = amount;
  const label = line.querySelector("label");
  label.htmlFor = input.id;
  label.textContent = name;
  const remove = line.querySelector("button");
  remove.setAttribute("aria-label", `Remove ${name}`);
  remove.addEventListener("click", () => {
    line.remove();
    addAdjustment.disabled = false;
    addAdjustment.focus();
    refresh();
  });
  adjustments.append(line);
  addAdjustment.disabled = adjustments.childElementCount >= 25;
  return input;
}

function showExample() {
  nextAdjustment = 0;
  adjustments.replaceChildren();
  addLine("Accrued interest", "4");
  addLine("Cash-like item", "-2");
}

function setStatus(message, isError = false) {
  status.textContent = message;
  status.classList.toggle("error", isError);
}

function numberText(value, minimumDecimals = 2) {
  const [whole, fraction = ""] = value.split(".");
  const grouped = whole.replace(/\B(?=(\d{3})+(?!\d))/g, ",").replace(/^-/, "−");
  const decimals = fraction.replace(/0+$/, "").padEnd(minimumDecimals, "0");
  return decimals ? `${grouped}.${decimals}` : grouped;
}

function changeText(value) {
  if (Number(value) === 0) return "0.00 USDm";
  const sign = value.startsWith("-") ? "" : "+";
  return `${sign}${numberText(value)} USDm`;
}

function renderComparison(result, row, column) {
  selectedCell = [row, column];
  for (const button of grid.querySelectorAll("button")) {
    const selected = Number(button.dataset.row) === row && Number(button.dataset.column) === column;
    button.setAttribute("aria-pressed", String(selected));
  }
  const [multiple, ...values] = result.rows[row];
  const debt = numberText(result.debts[column]);
  byId("selected-scenario").textContent =
    `${numberText(multiple)}× entry EV/EBITDA · ${debt} USDm net debt · ${numberText(values[column])} USDm equity`;
  byId("multiple-effect").textContent = changeText(result.multipleEffects[row]);
  byId("debt-effect").textContent = changeText(result.debtEffects[column]);
  byId("equity-change").textContent = changeText(result.equityChanges[row][column]);
  byId("comparison").hidden = false;
}

function renderTarget(target) {
  byId("target").hidden = !target;
  if (!target) return;
  byId("target-values").hidden = Boolean(target.error);
  if (target.error) {
    byId("target-message").textContent = target.error;
    return;
  }
  byId("target-message").textContent = target.positiveMultiple
    ? "" : "The implied multiple is outside the positive range of the sensitivity grid.";
  byId("target-multiple").textContent =
    `${target.rounded ? "≈ " : ""}${numberText(target.multiple)}×`;
  byId("target-net-debt").textContent = `${numberText(target.netDebt)} USDm`;
}

function render(result) {
  byId("benchmark").textContent = `${numberText(result.benchmark)}×`;
  byId("enterprise-value").textContent = numberText(result.enterpriseValue);
  byId("net-debt").textContent = `${numberText(result.debts[1])} USDm`;
  byId("equity-value").textContent = numberText(result.rows[2][2]);
  grid.replaceChildren();
  const header = grid.createTHead().insertRow();
  const title = document.createElement("th");
  title.scope = "col";
  title.textContent = "Entry EV/EBITDA";
  header.append(title);
  for (const netDebt of result.debts) {
    const column = document.createElement("th");
    const units = document.createElement("small");
    column.scope = "col";
    units.textContent = "Net debt · USDm";
    column.append(units, numberText(netDebt, 0));
    header.append(column);
  }
  const values = result.rows.flatMap((row) => row.slice(1).map(Number));
  const low = Math.min(...values);
  const spread = Math.max(...values) - low;
  const body = grid.createTBody();
  result.rows.forEach(([multiple, ...cells], rowIndex) => {
    const row = body.insertRow();
    const name = document.createElement("th");
    name.scope = "row";
    name.textContent = `${numberText(multiple)}×`;
    row.append(name);
    cells.forEach((value, columnIndex) => {
      const cell = row.insertCell();
      const button = document.createElement("button");
      button.type = "button";
      button.className = "grid-cell";
      button.dataset.row = rowIndex;
      button.dataset.column = columnIndex;
      button.textContent = numberText(value);
      const base = rowIndex === 2 && columnIndex === 1;
      button.setAttribute("aria-label",
        `${base ? "Base scenario. " : ""}${name.textContent} entry multiple, ${numberText(result.debts[columnIndex])} USD million net debt, ${button.textContent} USD million equity`);
      button.addEventListener("click", () => renderComparison(result, rowIndex, columnIndex));
      cell.append(button);
      cell.dataset.band = spread ? Math.min(4, Math.floor(5 * (Number(value) - low) / spread)) : 2;
      if (base) cell.className = "base";
    });
  });
  renderComparison(result, ...selectedCell);
  renderTarget(result.target);
}

async function submit(path, scenario, signal) {
  if (nativeDashboard) {
    return nativeDashboard.postMessage({ path, scenario: scenario ?? null });
  }
  const response = await fetch(path, scenario ? {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(scenario),
    signal,
  } : undefined);
  if (!response.ok) {
    const detail = await response.json().catch(() => ({}));
    throw new Error(detail.error || "The local dashboard could not process the request.");
  }
  return path === "/api/csv" ? response.blob() : response.json();
}

async function refresh() {
  if (!byId("sector").value) return;
  currentRequest?.abort();
  currentRequest = new AbortController();
  const { signal } = currentRequest;
  lastScenario = null;
  download.disabled = true;
  const scenario = Object.fromEntries(inputs.map((id) => [id, byId(id).value]));
  scenario.adjustments = Array.from(adjustments.querySelectorAll("input"), (input) => input.value);
  try {
    const result = await submit("/api/grid", scenario, signal);
    if (signal.aborted) return;
    render(result);
    lastScenario = scenario;
    download.disabled = false;
    setStatus("");
  } catch (error) {
    if (signal.aborted) return;
    grid.replaceChildren();
    byId("comparison").hidden = true;
    byId("target").hidden = true;
    for (const id of ["benchmark", "enterprise-value", "net-debt", "equity-value"]) {
      byId(id).textContent = "—";
    }
    setStatus(error.message, true);
  }
}

form.addEventListener("input", refresh);
form.addEventListener("submit", (event) => event.preventDefault());
form.addEventListener("reset", () => {
  window.setTimeout(() => {
    selectedCell = [2, 1];
    showExample();
    refresh();
  }, 0);
});
addAdjustment.addEventListener("click", () => {
  addLine(`Adjustment ${nextAdjustment + 1}`, "0").focus();
  refresh();
});
download.addEventListener("click", async () => {
  if (!lastScenario) return;
  try {
    const csv = await submit("/api/csv", lastScenario);
    if (nativeDashboard) return;
    const file = URL.createObjectURL(csv);
    const link = document.createElement("a");
    link.href = file;
    link.download = "sensitivity.csv";
    link.click();
    setTimeout(() => URL.revokeObjectURL(file), 1000);
  } catch (error) {
    setStatus(error.message, true);
  }
});

async function start() {
  try {
    const snapshot = await submit("/api/benchmark");
    byId("source").href = snapshot.source;
    byId("source").textContent = `Damodaran · NYU Stern · ${snapshot.date}`;
    const sector = byId("sector");
    for (const name of snapshot.sectors) {
      sector.add(new Option(name, name, name === snapshot.defaultSector));
    }
    showExample();
    await refresh();
  } catch (error) {
    setStatus(error.message, true);
  }
}

start();
