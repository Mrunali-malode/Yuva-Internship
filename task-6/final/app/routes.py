"""HTTP layer: REST API under /api plus the single-page frontend at /."""
import csv
import io
import sqlite3
from datetime import date

from flask import Blueprint, Response, current_app, jsonify, render_template, request
from .db import get_db
from .validators import (CATEGORIES, csv_safe, escape_like, is_iso_date, is_month,
                         validate_budget, validate_expense)

bp = Blueprint("main", __name__)


def _row(r):
    return dict(r) if r else None


@bp.get("/")
def index():
    return render_template("index.html", categories=CATEGORIES)


def _filters():
    """Shared by the list and export endpoints so both always filter identically.
    Returns (sql, params, error_response)."""
    sql, params = "SELECT * FROM expenses WHERE 1=1", []
    cat, start, end = (request.args.get(k) for k in ("category", "start", "end"))
    q = (request.args.get("q") or "").strip()
    for name, value in (("start", start), ("end", end)):   # BUG-03 fix
        if value and not is_iso_date(value):
            return None, None, (jsonify(error=f"{name} must be a date in YYYY-MM-DD format"), 400)
    if len(q) > 100:
        return None, None, (jsonify(error="q must be 100 characters or fewer"), 400)
    if cat:
        sql += " AND category = ?"; params.append(cat)
    if start:
        sql += " AND date >= ?"; params.append(start)
    if end:
        sql += " AND date <= ?"; params.append(end)
    if q:                                                    # CAP-03: literal, case-insensitive title search
        sql += " AND title LIKE ? ESCAPE '\\'"; params.append(f"%{escape_like(q)}%")
    return sql + " ORDER BY date DESC, id DESC", params, None


@bp.get("/api/expenses")
def list_expenses():
    """Optional filters: ?category=Food&start=2026-01-01&end=2026-01-31&q=coffee
    Optional paging:   ?limit=50&offset=0   (limit 1-1000, offset >= 0)"""
    sql, params, err = _filters()
    if err:
        return err
    limit = request.args.get("limit")        # ENH-04: pagination
    if limit is not None:
        try:
            limit, offset = int(limit), int(request.args.get("offset", "0"))
        except ValueError:
            return jsonify(error="limit and offset must be integers"), 400
        if not 1 <= limit <= 1000 or offset < 0:
            return jsonify(error="limit must be 1-1000 and offset must be >= 0"), 400
        sql += " LIMIT ? OFFSET ?"; params += [limit, offset]
    rows = get_db().execute(sql, params).fetchall()
    return jsonify([dict(r) for r in rows])


@bp.get("/api/export.csv")
def export_csv():
    """CAP-02: download the (optionally filtered) expenses as CSV, formula-injection safe."""
    sql, params, err = _filters()
    if err:
        return err
    db_path = current_app.config["DATABASE"]

    def generate():
        # Streamed in 1000-row chunks so memory stays flat for any table size. The generator runs
        # after Flask has closed the request's connection, so it owns a dedicated read-only one.
        conn = sqlite3.connect(db_path, timeout=10); conn.row_factory = sqlite3.Row
        try:
            buf = io.StringIO(); w = csv.writer(buf)
            w.writerow(["id", "date", "title", "category", "amount"])
            for n, r in enumerate(conn.execute(sql, params), 1):
                w.writerow([r["id"], r["date"], csv_safe(r["title"]), r["category"], f"{r['amount']:.2f}"])
                if n % 1000 == 0:
                    yield buf.getvalue(); buf.seek(0); buf.truncate()
            yield buf.getvalue()
        finally:
            conn.close()

    return Response(generate(), mimetype="text/csv",
                    headers={"Content-Disposition": "attachment; filename=expenses.csv"})


@bp.post("/api/expenses")
def create_expense():
    clean, errors = validate_expense(request.get_json(silent=True))
    if errors:
        return jsonify(errors=errors), 400
    db = get_db()
    cur = db.execute("INSERT INTO expenses (title, amount, category, date) VALUES (?,?,?,?)",
                     (clean["title"], clean["amount"], clean["category"], clean["date"]))
    db.commit()
    row = db.execute("SELECT * FROM expenses WHERE id = ?", (cur.lastrowid,)).fetchone()
    return jsonify(_row(row)), 201


@bp.get("/api/expenses/<int:expense_id>")
def get_expense(expense_id):
    row = get_db().execute("SELECT * FROM expenses WHERE id = ?", (expense_id,)).fetchone()
    if row is None:
        return jsonify(error="Expense not found"), 404
    return jsonify(_row(row))


@bp.put("/api/expenses/<int:expense_id>")
def update_expense(expense_id):
    clean, errors = validate_expense(request.get_json(silent=True))
    if errors:
        return jsonify(errors=errors), 400
    db = get_db()
    cur = db.execute("UPDATE expenses SET title=?, amount=?, category=?, date=? WHERE id=?",
                     (clean["title"], clean["amount"], clean["category"], clean["date"], expense_id))
    db.commit()
    if cur.rowcount == 0:
        return jsonify(error="Expense not found"), 404
    row = db.execute("SELECT * FROM expenses WHERE id = ?", (expense_id,)).fetchone()
    return jsonify(_row(row))


@bp.delete("/api/expenses/<int:expense_id>")
def delete_expense(expense_id):
    db = get_db()
    cur = db.execute("DELETE FROM expenses WHERE id = ?", (expense_id,))
    db.commit()
    if cur.rowcount == 0:
        return jsonify(error="Expense not found"), 404
    return "", 204


@bp.get("/api/summary")
def summary():
    """Aggregates computed in SQL, not Python, so it scales with data size."""
    db = get_db()
    total = db.execute("SELECT COALESCE(SUM(amount),0) AS t, COUNT(*) AS n FROM expenses").fetchone()
    by_cat = db.execute("SELECT category, ROUND(SUM(amount),2) AS total FROM expenses "
                        "GROUP BY category ORDER BY total DESC").fetchall()
    by_month = db.execute("SELECT substr(date,1,7) AS month, ROUND(SUM(amount),2) AS total "
                          "FROM expenses GROUP BY month ORDER BY month").fetchall()
    return jsonify(total=round(total["t"], 2), count=total["n"],
                   by_category=[dict(r) for r in by_cat],
                   by_month=[dict(r) for r in by_month])


# ---------------------------------------------------------------- budgets (CAP-01)
WARN_AT = 80   # percent of the limit at which a category switches from "ok" to "warning"


@bp.get("/api/budgets")
def list_budgets():
    rows = get_db().execute("SELECT category, monthly_limit AS \"limit\" FROM budgets ORDER BY category").fetchall()
    return jsonify([dict(r) for r in rows])


@bp.put("/api/budgets/<category>")
def set_budget(category):
    """Create or replace the monthly limit for one category (idempotent)."""
    if category not in CATEGORIES:
        return jsonify(error="Unknown category"), 404
    limit, errors = validate_budget(request.get_json(silent=True))
    if errors:
        return jsonify(errors=errors), 400
    db = get_db()
    db.execute("INSERT INTO budgets (category, monthly_limit) VALUES (?, ?) "
               "ON CONFLICT(category) DO UPDATE SET monthly_limit = excluded.monthly_limit", (category, limit))
    db.commit()
    return jsonify(category=category, limit=limit)


@bp.delete("/api/budgets/<category>")
def delete_budget(category):
    db = get_db()
    cur = db.execute("DELETE FROM budgets WHERE category = ?", (category,))
    db.commit()
    if cur.rowcount == 0:
        return jsonify(error="Budget not found"), 404
    return "", 204


@bp.get("/api/budgets/status")
def budget_status():
    """Spending vs. limit for one month (default: current month), one SQL query.
    state: ok (<80%), warning (80-100%), over (>100%)."""
    month = request.args.get("month") or date.today().strftime("%Y-%m")
    if not is_month(month):
        return jsonify(error="month must be in YYYY-MM format"), 400
    rows = get_db().execute(
        "SELECT b.category, b.monthly_limit AS lim, COALESCE(SUM(e.amount), 0) AS spent "
        "FROM budgets b LEFT JOIN expenses e "
        "  ON e.category = b.category AND e.date >= ? AND e.date <= ? "
        "GROUP BY b.category ORDER BY b.category", (f"{month}-01", f"{month}-31")).fetchall()
    out = []
    for r in rows:
        spent, lim = round(r["spent"], 2), r["lim"]
        # Decide the state from the exact amounts: the displayed percent is rounded, and
        # 79.99% must not become "80.0% -> warning" (bug CAP-BUG-01, found by test_state_thresholds).
        state = "over" if spent > lim else "warning" if spent * 100 >= lim * WARN_AT else "ok"
        out.append(dict(category=r["category"], limit=lim, spent=spent,
                        remaining=round(lim - spent, 2), percent=round(spent / lim * 100, 1), state=state))
    return jsonify(month=month, budgets=out)
