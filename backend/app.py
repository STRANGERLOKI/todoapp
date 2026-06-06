"""
To-Do Card Management App — Flask Backend
Tech: Python 3, Flask, SQLite3, JWT
No paid services. Runs on any Linux machine.
"""

import sqlite3
import os
import re
import uuid
import random
import string
from datetime import datetime, timezone
from functools import wraps

from flask import Flask, request, jsonify, g, send_from_directory
from flask_cors import CORS
from flask_jwt_extended import (
    JWTManager, create_access_token, jwt_required, get_jwt_identity
)
import bcrypt

# ─── App Config ───────────────────────────────────────────────────────────────

app = Flask(
    __name__,
    static_folder="../frontend",
    static_url_path=""
)
app.config["JWT_SECRET_KEY"] = os.environ.get("JWT_SECRET", "super-secret-change-in-prod-2024")
app.config["JWT_ACCESS_TOKEN_EXPIRES"] = False  # No expiry for dev / testing ease

CORS(app, origins="*", supports_credentials=True)
jwt = JWTManager(app)

DB_PATH = os.path.join(os.path.dirname(__file__), "todoapp.db")

# ─── Database ─────────────────────────────────────────────────────────────────

def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(DB_PATH)
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA journal_mode=WAL")
        g.db.execute("PRAGMA foreign_keys=ON")
    return g.db

@app.teardown_appcontext
def close_db(exc):
    db = g.pop("db", None)
    if db is not None:
        db.close()

def init_db():
    db = sqlite3.connect(DB_PATH)
    db.row_factory = sqlite3.Row
    db.executescript("""
        CREATE TABLE IF NOT EXISTS users (
            id          TEXT PRIMARY KEY,
            full_name   TEXT NOT NULL,
            email       TEXT NOT NULL UNIQUE,
            phone       TEXT NOT NULL UNIQUE,
            age         INTEGER NOT NULL,
            gender      TEXT NOT NULL,
            username    TEXT NOT NULL UNIQUE,
            password    TEXT NOT NULL,
            created_at  TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS cards (
            id          TEXT PRIMARY KEY,
            user_id     TEXT NOT NULL,
            title       TEXT,
            body        TEXT,
            is_starred  INTEGER NOT NULL DEFAULT 0,
            is_pinned   INTEGER NOT NULL DEFAULT 0,
            color       TEXT NOT NULL DEFAULT '#1e1e2e',
            created_at  TEXT NOT NULL,
            updated_at  TEXT NOT NULL,
            FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE
        );

        CREATE TABLE IF NOT EXISTS card_history (
            id          TEXT PRIMARY KEY,
            card_id     TEXT NOT NULL,
            user_id     TEXT NOT NULL,
            action      TEXT NOT NULL,
            title_snap  TEXT,
            body_snap   TEXT,
            changed_at  TEXT NOT NULL,
            FOREIGN KEY(card_id) REFERENCES cards(id) ON DELETE CASCADE
        );
    """)
    db.commit()
    db.close()

# ─── Helpers ──────────────────────────────────────────────────────────────────

def now_iso():
    return datetime.now(timezone.utc).isoformat()

def row_to_dict(row):
    if row is None:
        return None
    return dict(row)

def rows_to_list(rows):
    return [dict(r) for r in rows]

def log_history(db, card_id, user_id, action, title=None, body=None):
    db.execute(
        "INSERT INTO card_history (id, card_id, user_id, action, title_snap, body_snap, changed_at) VALUES (?,?,?,?,?,?,?)",
        (str(uuid.uuid4()), card_id, user_id, action, title, body, now_iso())
    )

def generate_username(full_name):
    parts = full_name.strip().lower().split()
    base = (parts[0][:5] if parts else "user")
    suffix = "".join(random.choices(string.digits, k=4))
    return f"{base}_{suffix}"

def error(msg, code=400):
    return jsonify({"error": msg}), code

def ok(data=None, msg="ok", code=200):
    payload = {"message": msg}
    if data is not None:
        payload.update(data if isinstance(data, dict) else {"data": data})
    return jsonify(payload), code

# ─── Auth Routes ──────────────────────────────────────────────────────────────

@app.post("/api/auth/suggest-username")
def suggest_username():
    body = request.get_json(silent=True) or {}
    full_name = body.get("full_name", "user")
    return ok({"username": generate_username(full_name)})

@app.post("/api/auth/check-unique")
def check_unique():
    """Check if email / phone / username is already taken."""
    body = request.get_json(silent=True) or {}
    field = body.get("field")
    value = body.get("value", "").strip()
    allowed = {"email", "phone", "username"}
    if field not in allowed:
        return error("Invalid field")
    db = get_db()
    row = db.execute(f"SELECT id FROM users WHERE {field}=?", (value,)).fetchone()
    return ok({"taken": row is not None})

@app.post("/api/auth/register")
def register():
    body = request.get_json(silent=True) or {}

    full_name = body.get("full_name", "").strip()
    email = body.get("email", "").strip().lower()
    phone = body.get("phone", "").strip()
    age = body.get("age")
    gender = body.get("gender", "").strip()
    username = body.get("username", "").strip().lower()
    password = body.get("password", "")

    # ── Server-side validations ──
    errors = {}

    if not re.fullmatch(r"[A-Za-z ]+", full_name):
        errors["full_name"] = "Full name can only contain letters and spaces."

    if not re.fullmatch(r"[a-zA-Z0-9]+@gmail\.com", email):
        errors["email"] = "Only Gmail addresses are accepted (e.g., name@gmail.com)."

    if not re.fullmatch(r"\d{10}", phone):
        errors["phone"] = "Phone number must be exactly 10 digits."

    try:
        age_int = int(age)
        if age_int < 14:
            errors["age"] = "Kid, grow up first! 🚫"
        elif age_int > 150:
            errors["age"] = "You're dead meat — don't enter my app! 💀"
    except (TypeError, ValueError):
        errors["age"] = "Age must be a valid number."

    if not gender:
        errors["gender"] = "Please select a gender."

    if not username or len(username) < 3:
        errors["username"] = "Username must be at least 3 characters."

    if not password or len(password) < 6:
        errors["password"] = "Password must be at least 6 characters."

    if errors:
        return jsonify({"errors": errors}), 422

    db = get_db()

    # ── Uniqueness checks ──
    if db.execute("SELECT id FROM users WHERE email=?", (email,)).fetchone():
        return jsonify({"errors": {"email": "This email is already registered."}}), 409
    if db.execute("SELECT id FROM users WHERE phone=?", (phone,)).fetchone():
        return jsonify({"errors": {"phone": "This phone number is already in use."}}), 409
    if db.execute("SELECT id FROM users WHERE username=?", (username,)).fetchone():
        return jsonify({"errors": {"username": "This username is already taken. Please choose another."}}), 409

    hashed = bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()
    user_id = str(uuid.uuid4())

    db.execute(
        "INSERT INTO users (id, full_name, email, phone, age, gender, username, password, created_at) VALUES (?,?,?,?,?,?,?,?,?)",
        (user_id, full_name, email, phone, age_int, gender, username, hashed, now_iso())
    )
    db.commit()

    token = create_access_token(identity=user_id)
    return ok({"token": token, "username": username, "full_name": full_name}, "Registered successfully", 201)


@app.post("/api/auth/login")
def login():
    body = request.get_json(silent=True) or {}
    username = body.get("username", "").strip().lower()
    password = body.get("password", "")

    db = get_db()
    user = row_to_dict(db.execute("SELECT * FROM users WHERE username=?", (username,)).fetchone())
    if not user or not bcrypt.checkpw(password.encode(), user["password"].encode()):
        return error("Invalid username or password.", 401)

    token = create_access_token(identity=user["id"])
    return ok({
        "token": token,
        "username": user["username"],
        "full_name": user["full_name"],
        "user_id": user["id"]
    }, "Login successful")


@app.get("/api/auth/me")
@jwt_required()
def me():
    uid = get_jwt_identity()
    db = get_db()
    user = row_to_dict(db.execute(
        "SELECT id, full_name, email, phone, age, gender, username, created_at FROM users WHERE id=?", (uid,)
    ).fetchone())
    if not user:
        return error("User not found", 404)
    return ok(user)

# ─── Cards Routes ─────────────────────────────────────────────────────────────

@app.get("/api/cards")
@jwt_required()
def get_cards():
    uid = get_jwt_identity()
    db = get_db()
    q = request.args.get("q", "").strip()
    if q:
        rows = db.execute(
            "SELECT * FROM cards WHERE user_id=? AND (title LIKE ? OR body LIKE ?) ORDER BY is_pinned DESC, updated_at DESC",
            (uid, f"%{q}%", f"%{q}%")
        ).fetchall()
    else:
        rows = db.execute(
            "SELECT * FROM cards WHERE user_id=? ORDER BY is_pinned DESC, updated_at DESC",
            (uid,)
        ).fetchall()
    return ok({"cards": rows_to_list(rows)})


@app.post("/api/cards")
@jwt_required()
def create_card():
    uid = get_jwt_identity()
    body = request.get_json(silent=True) or {}
    card_id = str(uuid.uuid4())
    title = body.get("title", "").strip() or None
    card_body = body.get("body", "").strip() or None
    color = body.get("color", "#1e1e2e")
    ts = now_iso()

    db = get_db()
    db.execute(
        "INSERT INTO cards (id, user_id, title, body, color, created_at, updated_at) VALUES (?,?,?,?,?,?,?)",
        (card_id, uid, title, card_body, color, ts, ts)
    )
    log_history(db, card_id, uid, "created", title, card_body)
    db.commit()

    card = row_to_dict(db.execute("SELECT * FROM cards WHERE id=?", (card_id,)).fetchone())
    return ok({"card": card}, "Card created", 201)


@app.get("/api/cards/<card_id>")
@jwt_required()
def get_card(card_id):
    uid = get_jwt_identity()
    db = get_db()
    card = row_to_dict(db.execute("SELECT * FROM cards WHERE id=? AND user_id=?", (card_id, uid)).fetchone())
    if not card:
        return error("Card not found", 404)
    return ok({"card": card})


@app.put("/api/cards/<card_id>")
@jwt_required()
def update_card(card_id):
    uid = get_jwt_identity()
    body = request.get_json(silent=True) or {}
    db = get_db()

    card = row_to_dict(db.execute("SELECT * FROM cards WHERE id=? AND user_id=?", (card_id, uid)).fetchone())
    if not card:
        return error("Card not found", 404)

    title = body.get("title", card["title"])
    card_body = body.get("body", card["body"])
    color = body.get("color", card["color"])
    ts = now_iso()

    db.execute(
        "UPDATE cards SET title=?, body=?, color=?, updated_at=? WHERE id=?",
        (title, card_body, color, ts, card_id)
    )
    log_history(db, card_id, uid, "updated", title, card_body)
    db.commit()

    updated = row_to_dict(db.execute("SELECT * FROM cards WHERE id=?", (card_id,)).fetchone())
    return ok({"card": updated}, "Card updated")


@app.patch("/api/cards/<card_id>/star")
@jwt_required()
def toggle_star(card_id):
    uid = get_jwt_identity()
    db = get_db()
    card = row_to_dict(db.execute("SELECT * FROM cards WHERE id=? AND user_id=?", (card_id, uid)).fetchone())
    if not card:
        return error("Card not found", 404)
    new_val = 0 if card["is_starred"] else 1
    db.execute("UPDATE cards SET is_starred=?, updated_at=? WHERE id=?", (new_val, now_iso(), card_id))
    log_history(db, card_id, uid, "starred" if new_val else "unstarred", card["title"], card["body"])
    db.commit()
    return ok({"is_starred": bool(new_val)})


@app.patch("/api/cards/<card_id>/pin")
@jwt_required()
def toggle_pin(card_id):
    uid = get_jwt_identity()
    db = get_db()
    card = row_to_dict(db.execute("SELECT * FROM cards WHERE id=? AND user_id=?", (card_id, uid)).fetchone())
    if not card:
        return error("Card not found", 404)
    new_val = 0 if card["is_pinned"] else 1
    db.execute("UPDATE cards SET is_pinned=?, updated_at=? WHERE id=?", (new_val, now_iso(), card_id))
    log_history(db, card_id, uid, "pinned" if new_val else "unpinned", card["title"], card["body"])
    db.commit()
    return ok({"is_pinned": bool(new_val)})


@app.delete("/api/cards/<card_id>")
@jwt_required()
def delete_card(card_id):
    uid = get_jwt_identity()
    db = get_db()
    card = db.execute("SELECT * FROM cards WHERE id=? AND user_id=?", (card_id, uid)).fetchone()
    if not card:
        return error("Card not found", 404)
    db.execute("DELETE FROM cards WHERE id=?", (card_id,))
    db.commit()
    return ok(msg="Card deleted")

# ─── Card History ─────────────────────────────────────────────────────────────

@app.get("/api/cards/<card_id>/history")
@jwt_required()
def card_history(card_id):
    uid = get_jwt_identity()
    db = get_db()

    card = db.execute("SELECT id FROM cards WHERE id=? AND user_id=?", (card_id, uid)).fetchone()
    if not card:
        return error("Card not found", 404)

    date_from = request.args.get("from")   # ISO string
    date_to   = request.args.get("to")     # ISO string

    query = "SELECT * FROM card_history WHERE card_id=?"
    params = [card_id]
    if date_from:
        query += " AND changed_at >= ?"
        params.append(date_from)
    if date_to:
        query += " AND changed_at <= ?"
        params.append(date_to)
    query += " ORDER BY changed_at DESC"

    rows = db.execute(query, params).fetchall()
    return ok({"history": rows_to_list(rows)})

# ─── Collections (simple tag-like grouping) ───────────────────────────────────

@app.get("/api/cards/starred")
@jwt_required()
def starred_cards():
    uid = get_jwt_identity()
    db = get_db()
    rows = db.execute(
        "SELECT * FROM cards WHERE user_id=? AND is_starred=1 ORDER BY updated_at DESC", (uid,)
    ).fetchall()
    return ok({"cards": rows_to_list(rows)})

# ─── Health check ─────────────────────────────────────────────────────────────

@app.get("/api/health")
def health():
    return ok({"status": "running"})

@app.get("/")
def home():
    return app.send_static_file("index.html")

# ─── Run ──────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    init_db()
    print("✅  Database initialised at:", DB_PATH)
    print("🚀  Starting server on http://localhost:5000")
    app.run(host="0.0.0.0", port=5000, debug=True)
