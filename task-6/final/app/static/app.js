// Frontend logic. Uses textContent (never innerHTML) so user input can't inject HTML (XSS).
const $ = (id) => document.getElementById(id);
const today = () => new Date().toISOString().slice(0, 10);
let editingId = null;                       // id of the expense being edited, or null
$("date").value = today();
$("month").value = today().slice(0, 7);

async function api(path, options) {
  const res = await fetch(path, options);
  if (res.status === 204) return null;
  const data = await res.json();
  if (!res.ok) throw new Error(data.errors ? Object.values(data.errors).join("; ") : data.error);
  return data;
}
const json = (method, body) => ({ method, headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });
function el(tag, text, cls) { const e = document.createElement(tag); if (text !== undefined) e.textContent = text; if (cls) e.className = cls; return e; }
function cell(tr, text, cls) { tr.appendChild(el("td", text, cls)); }

function query() {
  const p = new URLSearchParams();
  if ($("filter").value) p.set("category", $("filter").value);
  if ($("search").value.trim()) p.set("q", $("search").value.trim());
  return p.toString();
}

function startEdit(e) {
  editingId = e.id;
  $("title").value = e.title; $("amount").value = e.amount; $("category").value = e.category; $("date").value = e.date;
  $("form-title").textContent = "Edit expense #" + e.id; $("submit").textContent = "Save changes"; $("cancel").hidden = false;
  $("title").focus(); $("error").textContent = "";
}
function stopEdit() {
  editingId = null; $("form").reset(); $("date").value = today();
  $("form-title").textContent = "Add expense"; $("submit").textContent = "Add expense"; $("cancel").hidden = true;
}

async function refreshBudgets() {
  try {
    const s = await api("/api/budgets/status?month=" + encodeURIComponent($("month").value || today().slice(0, 7)));
    const box = $("budgets"); box.replaceChildren();
    const byCat = Object.fromEntries(s.budgets.map((b) => [b.category, b]));
    let alerts = 0;
    [...$("category").options].forEach((o) => {
      const b = byCat[o.value], row = el("div", undefined, "budget");
      row.appendChild(el("span", o.value));
      const input = el("input"); input.type = "number"; input.min = "0.01"; input.step = "0.01";
      input.placeholder = "No limit"; input.setAttribute("aria-label", o.value + " monthly limit");
      if (b) {
        if (b.state !== "ok") alerts++;
        const track = el("div", undefined, "track"), fill = el("div", undefined, "fill " + b.state);
        fill.style.width = Math.min(b.percent, 100) + "%"; track.appendChild(fill); row.appendChild(track);
        const txt = el("span", `${b.spent.toFixed(2)} / ${b.limit.toFixed(2)} `);
        txt.appendChild(el("span", b.state === "over" ? "OVER by " + Math.abs(b.remaining).toFixed(2) : b.percent + "%", "tag " + b.state));
        row.appendChild(txt); input.value = b.limit;
      } else { row.appendChild(el("span", "")); row.appendChild(el("span", "—")); }
      const save = el("button", "Set");
      save.onclick = async () => {
        $("budget-error").textContent = "";
        try {
          if (input.value === "" && b) await api("/api/budgets/" + o.value, { method: "DELETE" });
          else if (input.value !== "") await api("/api/budgets/" + o.value, json("PUT", { limit: parseFloat(input.value) }));
          refreshBudgets();
        } catch (err) { $("budget-error").textContent = err.message; }
      };
      const wrap = el("span"); wrap.appendChild(input); row.appendChild(wrap); row.appendChild(save); box.appendChild(row);
    });
    $("alerts").textContent = alerts;
  } catch (err) { $("budget-error").textContent = "Could not load budgets: " + err.message; }
}

async function refresh() {
  try {
    const q = query();
    $("export").href = "/api/export.csv" + (q ? "?" + q : "");
    const [expenses, summary] = await Promise.all([api("/api/expenses" + (q ? "?" + q : "")), api("/api/summary")]);
    $("total").textContent = summary.total.toFixed(2);
    $("count").textContent = summary.count;

    const breakdown = $("breakdown"); breakdown.replaceChildren();
    summary.by_category.forEach((c) => {
      const row = el("div", `${c.category}: ${c.total.toFixed(2)}`), bar = el("div", undefined, "bar");
      bar.style.width = (summary.total ? (c.total / summary.total) * 100 : 0) + "%";
      row.appendChild(bar); breakdown.appendChild(row);
    });

    const tbody = $("rows"); tbody.replaceChildren();
    $("empty").hidden = expenses.length > 0;
    expenses.forEach((e) => {
      const tr = el("tr"); if (e.id === editingId) tr.className = "editing";
      cell(tr, e.date); cell(tr, e.title); cell(tr, e.category); cell(tr, e.amount.toFixed(2), "amt");
      const td = el("td"), edit = el("button", "Edit"), del = el("button", "Delete");
      edit.onclick = () => { startEdit(e); refresh(); };
      del.onclick = async () => {
        if (!confirm(`Delete "${e.title}"?`)) return;
        try { await api("/api/expenses/" + e.id, { method: "DELETE" }); if (editingId === e.id) stopEdit(); refresh(); refreshBudgets(); }
        catch (err) { $("error").textContent = err.message; }
      };
      td.append(edit, " ", del); tr.appendChild(td); tbody.appendChild(tr);
    });
  } catch (err) { $("error").textContent = "Could not load data: " + err.message; }
}

$("form").addEventListener("submit", async (ev) => {
  ev.preventDefault(); $("error").textContent = "";
  const body = { title: $("title").value, amount: parseFloat($("amount").value), category: $("category").value, date: $("date").value };
  try {
    if (editingId) await api("/api/expenses/" + editingId, json("PUT", body));
    else await api("/api/expenses", json("POST", body));
    stopEdit(); refresh(); refreshBudgets();
  } catch (err) { $("error").textContent = err.message; }
});
$("cancel").addEventListener("click", () => { stopEdit(); refresh(); });
$("filter").addEventListener("change", refresh);
$("month").addEventListener("change", refreshBudgets);
let timer; $("search").addEventListener("input", () => { clearTimeout(timer); timer = setTimeout(refresh, 250); });  // debounce
refresh(); refreshBudgets();
