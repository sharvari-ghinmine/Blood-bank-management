from flask import Flask, render_template, request, redirect, url_for, flash, send_file, session
import sqlite3
from reportlab.pdfgen import canvas
import io
from werkzeug.security import generate_password_hash, check_password_hash
from functools import wraps

app = Flask(__name__)
app.secret_key = "secret123"  # change to a stronger secret in production


def get_db():
    conn = sqlite3.connect("bloodbank_full.db")
    conn.row_factory = sqlite3.Row
    return conn


def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if "user_id" not in session:
            flash("Please log in to access that page.")
            return redirect(url_for("login"))
        return f(*args, **kwargs)
    return decorated_function


@app.route("/")
@login_required
def index():
    conn = get_db()
    stock = conn.execute("SELECT * FROM blood_stock").fetchall()
    return render_template("dashboard.html", stock=stock)


@app.route("/signup", methods=["GET", "POST"])
def signup():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        if not name or not email or not password:
            flash("Please fill all fields.")
            return redirect(url_for("signup"))

        conn = get_db()
        existing = conn.execute("SELECT * FROM users WHERE email = ?", (email,)).fetchone()
        if existing:
            flash("Email already registered. Please login or use a different email.")
            return redirect(url_for("signup"))

        hashed = generate_password_hash(password)
        conn.execute("INSERT INTO users(name, email, password) VALUES(?, ?, ?)", (name, email, hashed))
        conn.commit()
        flash("Account created! Please log in.")
        return redirect(url_for("login"))

    return render_template("signup.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        conn = get_db()
        user = conn.execute("SELECT * FROM users WHERE email = ?", (email,)).fetchone()
        if user and check_password_hash(user["password"], password):
            session["user_id"] = user["id"]
            session["user_name"] = user["name"]
            flash(f"Welcome back, {user['name']}!")
            return redirect(url_for("index"))
        flash("Invalid credentials")
        return redirect(url_for("login"))

    return render_template("login.html")


@app.route("/logout")
def logout():
    session.clear()
    flash("You have been logged out.")
    return redirect(url_for("login"))


@app.route("/donors")
@login_required
def donors():
    conn = get_db()
    donors = conn.execute("SELECT * FROM donors").fetchall()
    return render_template("donors.html", donors=donors)


@app.route("/add_donor", methods=["POST"])
@login_required
def add_donor():
    name = request.form.get("name", "").strip()
    blood = request.form.get("blood", "").strip().upper()
    age = request.form.get("age", "").strip()
    phone = request.form.get("phone", "").strip()

    if not name or not blood:
        flash("Name and Blood group are required.")
        return redirect(url_for("donors"))

    conn = get_db()
    conn.execute(
        "INSERT INTO donors(name, blood_group, age, phone) VALUES (?, ?, ?, ?)",
        (name, blood, age if age else None, phone if phone else None)
    )
    conn.commit()
    flash("Donor added.")
    return redirect(url_for("donors"))


@app.route("/stock")
@login_required
def stock():
    conn = get_db()
    stock = conn.execute("SELECT * FROM blood_stock").fetchall()
    return render_template("stock.html", stock=stock)


@app.route("/update_stock", methods=["POST"])
@login_required
def update_stock():
    # Supports multiple blood groups update: uses getlist
    bloods = request.form.getlist("blood")
    units = request.form.getlist("units")

    if not bloods or not units or len(bloods) != len(units):
        flash("Invalid stock update form submission.")
        return redirect(url_for("stock"))

    conn = get_db()
    for bg, u in zip(bloods, units):
        try:
            val = int(u)
        except ValueError:
            val = 0
        conn.execute("UPDATE blood_stock SET units = ? WHERE blood_group = ?", (val, bg))
    conn.commit()
    flash("Stock updated.")
    return redirect(url_for("stock"))


@app.route("/export_pdf")
@login_required
def export_pdf():
    conn = get_db()
    donors = conn.execute("SELECT * FROM donors").fetchall()
    buffer = io.BytesIO()
    p = canvas.Canvas(buffer)
    p.drawString(100, 800, "Donor List Report")
    y = 760
    for d in donors:
        line = f"{d['name']} | {d['blood_group']} | {d['age']} | {d['phone']}"
        p.drawString(50, y, line)
        y -= 18
        if y < 50:
            p.showPage()
            y = 800
    p.save()
    buffer.seek(0)
    return send_file(buffer, download_name="donors.pdf", as_attachment=True)


if __name__ == "__main__":
    app.run(debug=True)
