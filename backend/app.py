from flask import Flask, request, jsonify
from flask_cors import CORS
from database import db
from models import User, Expense, Budget
from datetime import datetime
import csv
from io import StringIO

app = Flask(__name__)
CORS(app)

app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///expenses.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db.init_app(app)

with app.app_context():
    db.create_all()


# -------------------- HOME --------------------
@app.route("/")
def home():
    return jsonify({"message": "Expense Tracker Running 🚀"})


# -------------------- REGISTER --------------------
@app.route("/register", methods=["POST"])
def register():
    data = request.json

    if User.query.filter_by(username=data["username"]).first():
        return jsonify({"message": "User already exists"}), 400

    user = User(
        username=data["username"],
        password=data["password"]
    )

    db.session.add(user)
    db.session.commit()

    return jsonify({"message": "Registered successfully"})


# -------------------- LOGIN --------------------
@app.route("/login", methods=["POST"])
def login():
    data = request.json

    user = User.query.filter_by(
        username=data["username"],
        password=data["password"]
    ).first()

    if not user:
        return jsonify({"message": "Invalid credentials"}), 401

    return jsonify({
        "message": "Login successful",
        "user_id": user.id
    })


# -------------------- ADD EXPENSE --------------------
@app.route("/add-expense", methods=["POST"])
def add_expense():
    data = request.json

    expense = Expense(
        user_id=int(data["user_id"]),
        amount=float(data["amount"]),
        category=data["category"],
        date=datetime.strptime(data["date"], "%Y-%m-%d")
    )

    db.session.add(expense)
    db.session.commit()

    return jsonify({"message": "Expense Added"})


# -------------------- GET EXPENSES --------------------
@app.route("/expenses", methods=["GET"])
def get_expenses():
    user_id = int(request.args.get("user_id"))
    start = request.args.get("start")
    end = request.args.get("end")

    query = Expense.query.filter_by(user_id=user_id)

    if start and end:
        start_date = datetime.strptime(start, "%Y-%m-%d")
        end_date = datetime.strptime(end, "%Y-%m-%d")
        query = query.filter(Expense.date.between(start_date, end_date))

    expenses = query.all()

    result = []
    for e in expenses:
        result.append({
            "id": e.id,
            "amount": e.amount,
            "category": e.category,
            "date": e.date.strftime("%Y-%m-%d")
        })

    return jsonify(result)


# -------------------- SET BUDGET --------------------
@app.route("/set-budget", methods=["POST"])
def set_budget():
    data = request.json

    budget = Budget(
        user_id=int(data["user_id"]),
        category=data["category"],
        month=int(data["month"]),
        year=int(data["year"]),
        monthly_limit=float(data["monthly_limit"])
    )

    db.session.add(budget)
    db.session.commit()

    return jsonify({"message": "Budget Saved"})


# -------------------- SPEND VS BUDGET --------------------
@app.route("/spend-vs-budget", methods=["GET"])
def spend_vs_budget():
    user_id = int(request.args.get("user_id"))
    month = int(request.args.get("month"))
    year = int(request.args.get("year"))

    budgets = Budget.query.filter_by(
        user_id=user_id,
        month=month,
        year=year
    ).all()

    result = []

    for b in budgets:
        total_spent = db.session.query(
            db.func.sum(Expense.amount)
        ).filter(
            Expense.user_id == user_id,
            Expense.category == b.category,
            db.extract('month', Expense.date) == month,
            db.extract('year', Expense.date) == year
        ).scalar() or 0

        result.append({
            "category": b.category,
            "budget": float(b.monthly_limit),
            "spent": float(total_spent),
            "remaining": float(b.monthly_limit - total_spent)
        })

    return jsonify(result)


# -------------------- EXPORT CSV --------------------
@app.route("/export-csv", methods=["GET"])
def export_csv():
    user_id = int(request.args.get("user_id"))

    expenses = Expense.query.filter_by(user_id=user_id).all()

    si = StringIO()
    cw = csv.writer(si)

    cw.writerow(["Amount", "Category", "Date"])

    for e in expenses:
        cw.writerow([e.amount, e.category, e.date.strftime("%Y-%m-%d")])

    output = si.getvalue()

    return app.response_class(
        output,
        mimetype="text/csv",
        headers={"Content-Disposition": "attachment;filename=expenses.csv"}
    )


if __name__ == "__main__":
    app.run(debug=True)
