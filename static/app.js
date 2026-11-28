"use strict";
const el = id => document.getElementById(id);
const ui = Object.fromEntries(["mode", "example", "offline", "trace", "code", "preview", "review", "payload",
  "analyze", "quota", "error", "placeholder", "card", "source", "explanation", "evidence", "next_test", "expected", "tokens", "export", "export-note"]
  .map(id => [id, el(id)]));
let status = {}, token, trace, busy = false;
async function request(url, payload) {
  const response = await fetch(url, payload === undefined ? {} :
    {method: "POST", headers: {"Content-Type": "application/json"}, body: JSON.stringify(payload)});
  const data = await response.json();
  if (Number.isInteger(data.remaining)) status.remaining = data.remaining;
  if (!response.ok) throw Error(data.error || "Could not complete the request.");
  return data;
}
function update() {
  ui.mode.textContent = status.live ? "Live mode enabled" : "Offline demo";
  ui.quota.textContent = status.live ? `${status.remaining} of ${status.limit} local live attempts left. No automatic retries.` :
    "Live mode not configured. You can still preview the payload and try offline examples.";
  ui.offline.disabled = busy || !ui.example.value;
  ui.preview.disabled = busy || !ui.trace.value.trim();
  ui.analyze.disabled = busy || !token || !status.live || status.remaining <= 0;
}
function invalidate() {
  token = undefined;
  trace = undefined;
  ui.review.hidden = true;
  ui.payload.textContent = "";
  ui.card.hidden = true;
  ui.placeholder.hidden = false;
  ui.error.textContent = "";
  update();
}
async function action(fn) {
  if (busy) return;
  busy = true;
  ui.trace.readOnly = ui.code.readOnly = ui.example.disabled = true;
  ui.error.textContent = "";
  update();
  try { await fn(); }
  catch (error) { ui.error.textContent = error.message; }
  finally {
    busy = false;
    ui.trace.readOnly = ui.code.readOnly = ui.example.disabled = false;
    update();
  }
}
function render(data) {
  trace = data.trace;
  ui.export.hidden = ui["export-note"].hidden = !trace;
  ui.source.textContent = data.source;
  for (const id of ["explanation", "evidence", "next_test", "expected"]) ui[id].textContent = data.result[id];
  const usage = data.usage;
  ui.tokens.textContent = data.source === "Offline example" ? "Saved example. No API call was made." :
    Number.isInteger(usage.prompt_tokens) && Number.isInteger(usage.completion_tokens) ?
    `Meta reported ${usage.prompt_tokens} input and ${usage.completion_tokens} completion tokens.` : "Meta did not report token counts.";
  if (Number.isFinite(trace?.estimated_cost_usd)) ui.tokens.textContent +=
    ` Estimated cost: $${trace.estimated_cost_usd.toFixed(7)}. Confirm billed spend in Meta Usage.`;
  ui.placeholder.hidden = true;
  ui.card.hidden = false;
}
ui.export.addEventListener("click", () => {
  if (!trace) return;
  const url = URL.createObjectURL(new Blob([JSON.stringify(trace, null, 2)], {type: "application/json"}));
  const link = document.createElement("a");
  link.href = url;
  link.download = "traceback-coach-ember-trace.json";
  link.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
});
ui.example.addEventListener("change", () => {
  const item = status.examples[ui.example.value];
  if (item) { ui.trace.value = item.trace; ui.code.value = item.code; }
  invalidate();
});
for (const control of [ui.trace, ui.code]) control.addEventListener("input", () => {
  ui.example.value = "";
  invalidate();
});
ui.offline.addEventListener("click", () => action(async () => render(await request("/api/example", {id: ui.example.value}))));
ui.preview.addEventListener("click", () => action(async () => {
  token = undefined;
  ui.review.hidden = true;
  const data = await request("/api/preview", {trace: ui.trace.value, code: ui.code.value});
  token = data.token;
  ui.payload.textContent = data.payload;
  ui.review.hidden = false;
}));
ui.analyze.addEventListener("click", () => action(async () => {
  const approved = token;
  token = undefined;
  update();
  render(await request("/api/analyze", {token: approved}));
}));
action(async () => {
  status = await request("/api/status");
  for (const [id, item] of Object.entries(status.examples)) ui.example.add(new Option(item.title, id));
});
