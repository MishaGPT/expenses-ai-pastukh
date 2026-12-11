import os
from datetime import datetime, timezone

from flask import Flask, redirect, render_template, request, url_for
from google.cloud import firestore

app = Flask(__name__)

# Підключення до хмарної БД Google Firestore
db = firestore.Client()
expenses = db.collection("expenses")

CATEGORIES = ["Продукти", "Транспорт", "Житло", "Розваги", "Навчання", "Інше"]


@app.route("/")
def index():
    category = request.args.get("category", "")
    query = expenses.order_by("created_at", direction=firestore.Query.DESCENDING)
    items = []
    for d in query.stream():
        item = d.to_dict()
        item["_id"] = d.id
        if not category or item["category"] == category:
            items.append(item)
    total = round(sum(i["amount"] for i in items), 2)
    by_cat = {}
    for i in items:
        by_cat[i["category"]] = round(by_cat.get(i["category"], 0) + i["amount"], 2)
    return render_template("index.html", items=items, total=total, by_cat=by_cat,
                           categories=CATEGORIES, current=category)


@app.route("/add", methods=["POST"])
def add():
    user_name = request.form.get("user_name", "").strip()
    category = request.form.get("category", "Інше")
    description = request.form.get("description", "").strip()
    try:
        amount = round(float(request.form.get("amount", "0").replace(",", ".")), 2)
    except ValueError:
        amount = 0
    if user_name and amount > 0 and category in CATEGORIES:
        expenses.add({
            "user_name": user_name,
            "category": category,
            "amount": amount,
            "description": description,
            "created_at": datetime.now(timezone.utc),
        })
    return redirect(url_for("index"))


@app.route("/delete/<item_id>", methods=["POST"])
def delete(item_id):
    expenses.document(item_id).delete()
    return redirect(url_for("index"))


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 8080))
    app.run(host="0.0.0.0", port=port, debug=True)
