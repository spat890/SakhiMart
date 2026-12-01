import math
import os
import sqlite3
from pathlib import Path

from flask import (
    Blueprint,
    Flask,
    abort,
    current_app,
    flash,
    g,
    jsonify,
    redirect,
    render_template,
    request,
    session,
    url_for,
)
from werkzeug.security import check_password_hash, generate_password_hash

BASE_DIR = Path(__file__).resolve().parent
SCHEMA_PATH = BASE_DIR / "schema.sql"
DB_PATH = BASE_DIR / "instance" / "sakhimart.db"
DEMO_PHONE = "9000000000"
DEMO_PASSWORD = "sakhi123"
MIN_PASSWORD_LENGTH = 8

main = Blueprint("main", __name__)


def get_db():
    if "db" not in g:
        database_path = current_app.config["DATABASE"]
        Path(database_path).parent.mkdir(parents=True, exist_ok=True)
        g.db = sqlite3.connect(database_path, timeout=10)
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA foreign_keys = ON")
    return g.db


def close_db(_error=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_db():
    db = get_db()
    with SCHEMA_PATH.open(encoding="utf-8") as schema:
        db.executescript(schema.read())
    db.execute(
        """
        INSERT OR IGNORE INTO users
            (id, name, phone, password_hash, role)
        VALUES (?, ?, ?, ?, ?)
        """,
        (
            1,
            "Demo Seller",
            DEMO_PHONE,
            generate_password_hash(DEMO_PASSWORD),
            "seller",
        ),
    )
    db.commit()


def balance_for(user_id):
    if user_id is None:
        return 0.0
    row = get_db().execute(
        """
        SELECT COALESCE(
            SUM(CASE WHEN kind = 'deposit' THEN amount ELSE -amount END), 0
        ) AS balance
        FROM transactions
        WHERE user_id = ?
        """,
        (user_id,),
    ).fetchone()
    return float(row["balance"])


def validate_product(name, price, stock):
    if not name:
        return "Product name is required."
    if len(name) > 100:
        return "Product name must be 100 characters or fewer."
    try:
        price_value = float(price)
        stock_value = int(stock)
    except (TypeError, ValueError):
        return "Price must be a number and stock must be a whole number."
    if not math.isfinite(price_value) or price_value <= 0:
        return "Price must be a finite number greater than zero."
    if stock_value < 0 or stock_value > 1_000_000_000:
        return "Stock must be between 0 and 1,000,000,000."
    return None


def validate_transaction(kind, amount, user_id):
    if kind not in ("deposit", "withdraw"):
        return "Choose deposit or withdraw."
    try:
        value = float(amount)
    except (TypeError, ValueError):
        return "Amount must be a number."
    if not math.isfinite(value) or value <= 0:
        return "Amount must be a finite number greater than zero."
    if kind == "withdraw":
        balance = balance_for(user_id)
        if value > balance:
            return f"Withdrawal exceeds available balance of Rs {balance:.2f}."
    return None


@main.before_app_request
def load_logged_in_user():
    user_id = session.get("user_id")
    g.user = None
    if user_id is not None:
        g.user = get_db().execute(
            "SELECT id, name, phone, role FROM users WHERE id = ?",
            (user_id,),
        ).fetchone()
        if g.user is None:
            session.clear()


@main.get("/")
def index():
    db = get_db()
    user_id = session.get("user_id")
    products = db.execute(
        """
        SELECT p.*, u.name AS seller_name
        FROM products AS p
        JOIN users AS u ON u.id = p.seller_id
        ORDER BY p.id DESC
        """
    ).fetchall()
    recent_transactions = []
    if user_id:
        recent_transactions = db.execute(
            """
            SELECT * FROM transactions
            WHERE user_id = ?
            ORDER BY id DESC
            LIMIT 5
            """,
            (user_id,),
        ).fetchall()
    return render_template(
        "index.html",
        products=products,
        balance=balance_for(user_id),
        recent_transactions=recent_transactions,
        demo_phone=DEMO_PHONE,
        demo_password=DEMO_PASSWORD,
    )


@main.get("/health")
def health():
    get_db().execute("SELECT 1").fetchone()
    return jsonify(status="ok")


@main.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        phone = request.form.get("phone", "").strip()
        password = request.form.get("password", "")

        if not name or len(name) > 80 or not phone.isdigit() or len(phone) != 10:
            flash("Enter a name (up to 80 characters) and a 10 digit phone number.", "error")
            return render_template("register.html", name=name, phone=phone), 400
        if len(password) < MIN_PASSWORD_LENGTH:
            flash(f"Password must be at least {MIN_PASSWORD_LENGTH} characters.", "error")
            return render_template("register.html", name=name, phone=phone), 400

        db = get_db()
        exists = db.execute(
            "SELECT 1 FROM users WHERE phone = ?", (phone,)
        ).fetchone()
        if exists:
            flash("That phone number is already registered.", "error")
            return render_template("register.html", name=name, phone=phone), 400

        db.execute(
            """
            INSERT INTO users (name, phone, password_hash, role)
            VALUES (?, ?, ?, ?)
            """,
            (name, phone, generate_password_hash(password), "seller"),
        )
        db.commit()
        flash("Account created. Please login.", "success")
        return redirect(url_for("main.login"))

    return render_template("register.html", name="", phone="")


@main.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        phone = request.form.get("phone", "").strip()
        password = request.form.get("password", "")
        user = get_db().execute(
            "SELECT * FROM users WHERE phone = ?", (phone,)
        ).fetchone()

        if user is None or not check_password_hash(user["password_hash"], password):
            current_app.logger.warning("Login failed.")
            flash("Invalid phone number or password.", "error")
            return render_template("login.html", phone=phone), 401

        session.clear()
        session["user_id"] = user["id"]
        current_app.logger.info("Login successful for user_id=%s", user["id"])
        flash(f"Welcome, {user['name']}!", "success")
        return redirect(url_for("main.index"))

    return render_template("login.html", phone="")


@main.post("/logout")
def logout():
    session.clear()
    flash("You have been logged out.", "success")
    return redirect(url_for("main.index"))


@main.route("/products", methods=["GET", "POST"])
def products():
    db = get_db()
    if request.method == "POST":
        if not session.get("user_id"):
            flash("Please login before adding a product.", "error")
            return redirect(url_for("main.login"))

        name = request.form.get("name", "").strip()
        price = request.form.get("price", "").strip()
        stock = request.form.get("stock", "").strip()
        error = validate_product(name, price, stock)
        if error:
            flash(error, "error")
        else:
            db.execute(
                """
                INSERT INTO products (seller_id, name, price, stock)
                VALUES (?, ?, ?, ?)
                """,
                (session["user_id"], name, float(price), int(stock)),
            )
            db.commit()
            flash("Product saved.", "success")
        return redirect(url_for("main.products"))

    rows = db.execute(
        """
        SELECT p.*, u.name AS seller_name
        FROM products AS p
        JOIN users AS u ON u.id = p.seller_id
        ORDER BY p.id DESC
        """
    ).fetchall()
    return render_template("products.html", products=rows)


@main.route("/transactions", methods=["GET", "POST"])
def transactions():
    db = get_db()
    user_id = session.get("user_id")
    if request.method == "POST":
        if not user_id:
            flash("Please login before recording a savings transaction.", "error")
            return redirect(url_for("main.login"))

        kind = request.form.get("kind", "").strip()
        amount = request.form.get("amount", "").strip()
        note = request.form.get("note", "").strip()
        if len(note) > 120:
            flash("Note must be 120 characters or fewer.", "error")
            return redirect(url_for("main.transactions"))

        # Lock the SQLite write transaction while checking the balance so two
        # simultaneous withdrawals cannot both spend the same available funds.
        db.execute("BEGIN IMMEDIATE")
        error = validate_transaction(kind, amount, user_id)
        if error:
            db.rollback()
            flash(error, "error")
        else:
            db.execute(
                """
                INSERT INTO transactions (user_id, kind, amount, note)
                VALUES (?, ?, ?, ?)
                """,
                (user_id, kind, float(amount), note),
            )
            db.commit()
            flash(f"{kind.title()} recorded.", "success")
        return redirect(url_for("main.transactions"))

    rows = []
    if user_id:
        rows = db.execute(
            """
            SELECT * FROM transactions
            WHERE user_id = ?
            ORDER BY id DESC
            """,
            (user_id,),
        ).fetchall()
    return render_template(
        "transactions.html",
        transactions=rows,
        balance=balance_for(user_id),
    )


def create_app(db_path=None):
    app = Flask(__name__)
    app.config.update(
        SECRET_KEY=os.environ.get("SAKHIMART_SECRET", "dev-only-secret-change-before-deployment"),
        DATABASE=str(db_path or DB_PATH),
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax",
        ADVISOR_ENABLED=False,
    )
    app.teardown_appcontext(close_db)
    app.register_blueprint(main)

    # The advisor is an optional module at import time, but its dependencies
    # are included in requirements.txt so the dashboard is available by default.
    try:
        from ai.business_advisor.dashboard import advisor_bp
        app.register_blueprint(advisor_bp)
        app.config["ADVISOR_ENABLED"] = True
    except ImportError as exc:
        app.logger.warning("Business Advisor unavailable: %s", exc)

    with app.app_context():
        init_db()
    return app


app = create_app()


if __name__ == "__main__":
    app.run(
        host="127.0.0.1",
        port=int(os.environ.get("PORT", "5000")),
        debug=os.environ.get("FLASK_DEBUG") == "1",
    )
