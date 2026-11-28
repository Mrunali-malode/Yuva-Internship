"""HTTP layer: REST API under /api plus the single-page frontend at /."""
from flask import Blueprint, jsonify, render_template, request
from .db import get_db
from .validators import CATEGORIES, is_iso_date, validate_expense

bp = Blueprint("main", __name__)


def _row(r):
    return dict(r) if r else None


@bp.get("/")
def index():
    return render_template("index.html", categories=CATEGORIES)


@bp.get("/api/expenses")
def list_expenses():
    """Optional filters: ?category=Food&start=2026-01-01&end=2026-01-31
    Optional paging:   ?limit=50&offset=0   (limit 1-1000, offset >= 0)"""
    sql, params = "SELECT * FROM expenses WHERE 1=1", []
    cat, start, end = (request.args.get(k) for k in ("category", "start", "end"))
    for name, value in (("start", start), ("end", end)):   # BUG-03 fix
        if value and not is_iso_date(value):
            return jsonify(error=f"{name} must be a date in YYYY-MM-DD format"), 400
    if cat:
        sql += " AND category = ?"; params.append(cat)
    if start:
        sql += " AND date >= ?"; params.append(start)
    if end:
        sql += " AND date <= ?"; params.append(end)
    sql += " ORDER BY date DESC, id DESC"   # parameterised: no SQL injection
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
