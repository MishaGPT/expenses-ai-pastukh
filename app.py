import os
from datetime import datetime, timezone

from flask import Flask, jsonify, redirect, render_template, request, url_for
from google.cloud import firestore

from ai import classify

app = Flask(__name__)
app.json.ensure_ascii = False  # кирилиця в JSON-відповідях без екранування

# Підключення до хмарної БД Google Firestore
db = firestore.Client()
expenses = db.collection("expenses")

CATEGORIES = ["Продукти", "Транспорт", "Житло", "Розваги", "Навчання", "Здоров’я", "Інше"]
AUTO = "auto"  # категорію визначає модуль ШІ


def load_items(category=""):
    items = []
    query = expenses.order_by("created_at", direction=firestore.Query.DESCENDING)
    for d in query.stream():
        item = d.to_dict()
        item["_id"] = d.id
        if not category or item["category"] == category:
            items.append(item)
    return items


@app.route("/")
def index():
    category = request.args.get("category", "")
    items = load_items(category)
    total = round(sum(i["amount"] for i in items), 2)
    by_cat = {}
    for i in items:
        by_cat[i["category"]] = round(by_cat.get(i["category"], 0) + i["amount"], 2)
    return render_template("index.html", items=items, total=total, by_cat=by_cat,
                           categories=CATEGORIES, current=category)


@app.route("/add", methods=["POST"])
def add():
    user_name = request.form.get("user_name", "").strip()
    category = request.form.get("category", AUTO)
    description = request.form.get("description", "").strip()
    try:
        amount = round(float(request.form.get("amount", "0").replace(",", ".")), 2)
    except ValueError:
        amount = 0
    ai_category, ai_confidence = classify(description) if description else (None, None)
    if category == AUTO:
        category = ai_category or "Інше"
    if user_name and amount > 0 and category in CATEGORIES:
        expenses.add({
            "user_name": user_name,
            "category": category,
            "amount": amount,
            "description": description,
            "ai_category": ai_category,
            "ai_confidence": ai_confidence,
            "created_at": datetime.now(timezone.utc),
        })
    return redirect(url_for("index"))


@app.route("/delete/<item_id>", methods=["POST"])
def delete(item_id):
    expenses.document(item_id).delete()
    return redirect(url_for("index"))


@app.route("/api/classify")
def api_classify():
    text = request.args.get("text", "").strip()
    if not text:
        return jsonify({"error": "Передайте параметр text"}), 400
    category, confidence = classify(text)
    return jsonify({"text": text, "category": category, "confidence": confidence})


@app.route("/stats")
def stats():
    items = load_items()
    total = sum(i["amount"] for i in items) or 1
    rows = {}
    for i in items:
        r = rows.setdefault(i["category"], {"count": 0, "sum": 0.0, "ai": 0, "conf": []})
        r["count"] += 1
        r["sum"] += i["amount"]
        if i.get("ai_category"):
            r["conf"].append(i["ai_confidence"])
            r["ai"] += i["ai_category"] == i["category"]
    table = []
    for c, r in sorted(rows.items(), key=lambda x: -x[1]["sum"]):
        table.append({
            "category": c, "count": r["count"], "sum": round(r["sum"], 2),
            "share": round(r["sum"] / total * 100, 1),
            "ai_match": f'{r["ai"]} з {len(r["conf"])}' if r["conf"] else "—",
            "confidence": round(sum(r["conf"]) / len(r["conf"]), 1) if r["conf"] else None,
        })
    return render_template("stats.html", table=table, total=round(sum(i["amount"] for i in items), 2),
                           count=len(items))


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 8080))
    app.run(host="0.0.0.0", port=port, debug=True)
