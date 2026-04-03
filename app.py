from flask import Flask, render_template, request, redirect, session, url_for, flash
import sqlite3
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
app.secret_key = "supersecretkey"
DB_NAME = "rentals.db"


def get_db_connection():
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_db_connection()

    conn.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT NOT NULL UNIQUE,
            email TEXT NOT NULL UNIQUE,
            password TEXT NOT NULL
        )
    """)

    conn.execute("""
        CREATE TABLE IF NOT EXISTS listings (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            location TEXT NOT NULL,
            price REAL NOT NULL,
            description TEXT NOT NULL,
            owner_id INTEGER,
            FOREIGN KEY (owner_id) REFERENCES users (id)
        )
    """)

    conn.commit()
    conn.close()


@app.route("/")
def index():
    conn = get_db_connection()

    search = request.args.get("search", "").strip()
    max_price = request.args.get("max_price", "").strip()

    query = "SELECT * FROM listings WHERE 1=1"
    params = []

    if search:
        query += " AND location LIKE ?"
        params.append(f"%{search}%")

    if max_price:
        query += " AND price <= ?"
        params.append(max_price)

    query += " ORDER BY id DESC"

    listings = conn.execute(query, params).fetchall()
    conn.close()

    return render_template("index.html", listings=listings, search=search, max_price=max_price)


@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        username = request.form["username"].strip()
        email = request.form["email"].strip()
        password = request.form["password"]

        if not username or not email or not password:
            flash("Please fill in all fields.", "warning")
            return redirect(url_for("register"))

        hashed_password = generate_password_hash(password)

        conn = get_db_connection()
        try:
            conn.execute(
                "INSERT INTO users (username, email, password) VALUES (?, ?, ?)",
                (username, email, hashed_password)
            )
            conn.commit()
            flash("Registration successful. Please log in.", "success")
            return redirect(url_for("login"))
        except sqlite3.IntegrityError:
            flash("Username or email already exists.", "danger")
        finally:
            conn.close()

    return render_template("register.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form["email"].strip()
        password = request.form["password"]

        conn = get_db_connection()
        user = conn.execute(
            "SELECT * FROM users WHERE email = ?",
            (email,)
        ).fetchone()
        conn.close()

        if user and check_password_hash(user["password"], password):
            session["user_id"] = user["id"]
            session["username"] = user["username"]
            flash("Login successful.", "success")
            return redirect(url_for("index"))
        else:
            flash("Invalid email or password.", "danger")

    return render_template("login.html")


@app.route("/logout")
def logout():
    session.clear()
    flash("Logged out successfully.", "info")
    return redirect(url_for("index"))


@app.route("/add", methods=["GET", "POST"])
def add_listing():
    if "user_id" not in session:
        flash("Please log in first.", "warning")
        return redirect(url_for("login"))

    if request.method == "POST":
        title = request.form["title"].strip()
        location = request.form["location"].strip()
        price = request.form["price"].strip()
        description = request.form["description"].strip()

        if not title or not location or not price or not description:
            flash("Please fill in all fields.", "warning")
            return redirect(url_for("add_listing"))

        conn = get_db_connection()
        conn.execute("""
            INSERT INTO listings (title, location, price, description, owner_id)
            VALUES (?, ?, ?, ?, ?)
        """, (title, location, price, description, session["user_id"]))
        conn.commit()
        conn.close()

        flash("Listing added successfully.", "success")
        return redirect(url_for("index"))

    return render_template("add_listing.html")


@app.route("/delete/<int:id>")
def delete_listing(id):
    if "user_id" not in session:
        flash("Please log in first.", "warning")
        return redirect(url_for("login"))

    conn = get_db_connection()
    listing = conn.execute("SELECT * FROM listings WHERE id = ?", (id,)).fetchone()

    if listing:
        conn.execute("DELETE FROM listings WHERE id = ?", (id,))
        conn.commit()
        flash("Listing deleted successfully.", "info")
    else:
        flash("Listing not found.", "danger")

    conn.close()
    return redirect(url_for("index"))


if __name__ == "__main__":
    init_db()
    app.run(debug=True)