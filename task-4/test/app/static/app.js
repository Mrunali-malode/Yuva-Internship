// Frontend logic. Uses textContent (never innerHTML) so user input can't inject HTML (XSS).
const $ = (id) => document.getElementById(id);
$("date").valueAsDate = new Date();

async function api(path, options) {
  const res = await fetch(path, options);
  if (res.status === 204) return null;
  const data = await res.json();
  if (!res.ok) throw new Error(data.errors ? Object.values(data.errors).join("; ") : data.error);
  return data;
}

function cell(tr, text) { const td = document.createElement("td"); td.textContent = text; tr.appendChild(td); }

async function refresh() {
  try {
    const cat = $("filter").value;
    const [expenses, summary] = await Promise.all([
      api("/api/expenses" + (cat ? "?category=" + encodeURIComponent(cat) : "")),
      api("/api/summary"),
    ]);
    $("total").textContent = summary.total.toFixed(2);
    $("count").textContent = summary.count;

    const breakdown = $("breakdown"); breakdown.replaceChildren();
    summary.by_category.forEach((c) => {
      const row = document.createElement("div");
      row.textContent = `${c.category}: ${c.total.toFixed(2)}`;
      const bar = document.createElement("div");
      bar.className = "bar"; bar.style.width = (summary.total ? (c.total / summary.total) * 100 : 0) + "%";
      row.appendChild(bar); breakdown.appendChild(row);
    });

    const tbody = $("rows"); tbody.replaceChildren();
    expenses.forEach((e) => {
      const tr = document.createElement("tr");
      cell(tr, e.date); cell(tr, e.title); cell(tr, e.category); cell(tr, e.amount.toFixed(2));
      const td = document.createElement("td"), btn = document.createElement("button");
      btn.textContent = "Delete";
      btn.onclick = async () => { await api("/api/expenses/" + e.id, { method: "DELETE" }); refresh(); };
      td.appendChild(btn); tr.appendChild(td); tbody.appendChild(tr);
    });
  } catch (err) { $("error").textContent = "Could not load data: " + err.message; }
}

$("form").addEventListener("submit", async (ev) => {
  ev.preventDefault(); $("error").textContent = "";
  try {
    await api("/api/expenses", {
      method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ title: $("title").value, amount: parseFloat($("amount").value),
                             category: $("category").value, date: $("date").value }),
    });
    $("title").value = ""; $("amount").value = ""; refresh();
  } catch (err) { $("error").textContent = err.message; }
});
$("filter").addEventListener("change", refresh);
refresh();
