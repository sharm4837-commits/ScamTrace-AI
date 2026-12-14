import json
import os
import sys

BACKEND_DIR = os.path.dirname(os.path.abspath(__file__))
ML_DIR = os.path.join(BACKEND_DIR, "..", "ml_model")
sys.path.insert(0, BACKEND_DIR)
sys.path.insert(0, ML_DIR)

from flask import Flask, request, jsonify
from flask_cors import CORS
from itsdangerous import URLSafeTimedSerializer, BadSignature, SignatureExpired
from werkzeug.security import generate_password_hash, check_password_hash

import database  # imported before chdir so DB path stays correct

os.chdir(ML_DIR)  # predict.py loads model.pkl using a relative path

from predict import check_url
from seller_risk import seller_risk, final_risk
from chat_ml import analyze_chat_ml

app = Flask(__name__)
CORS(app)

# College project: change this secret before any real deployment
SECRET_KEY = os.environ.get("SCAMTRACE_SECRET", "change-this-secret-key")
serializer = URLSafeTimedSerializer(SECRET_KEY)
TOKEN_MAX_AGE = 60 * 60 * 24  # 24 hours

database.init_db()


# ---------- helpers ----------
def make_token(user_id):
    return serializer.dumps({"uid": user_id})


def current_user_id():
    """Returns user id from 'Authorization: Bearer <token>' or None."""
    header = request.headers.get("Authorization", "")
    if not header.startswith("Bearer "):
        return None
    try:
        data = serializer.loads(header[7:], max_age=TOKEN_MAX_AGE)
        return data["uid"]
    except (BadSignature, SignatureExpired, KeyError):
        return None


# ---------- basic ----------
@app.route("/")
def home():
    return jsonify({"message": "ScamTrace AI backend is running"})


# ---------- auth ----------
@app.route("/api/register", methods=["POST"])
def register():
    data = request.get_json(silent=True) or {}
    name = (data.get("name") or "").strip()
    email = (data.get("email") or "").strip().lower()
    password = data.get("password") or ""

    if not name or "@" not in email or "." not in email:
        return jsonify({"error": "valid name and email are required"}), 400
    if len(password) < 6:
        return jsonify({"error": "password must be at least 6 characters"}), 400

    conn = database.get_conn()
    try:
        exists = conn.execute("SELECT id FROM users WHERE email = ?", (email,)).fetchone()
        if exists:
            return jsonify({"error": "email already registered"}), 409
        cur = conn.execute(
            "INSERT INTO users (name, email, password_hash, created_at) VALUES (?, ?, ?, ?)",
            (name, email, generate_password_hash(password), database.now()),
        )
        conn.commit()
        return jsonify({"message": "registered", "user_id": cur.lastrowid}), 201
    finally:
        conn.close()


@app.route("/api/login", methods=["POST"])
def login():
    data = request.get_json(silent=True) or {}
    email = (data.get("email") or "").strip().lower()
    password = data.get("password") or ""

    conn = database.get_conn()
    try:
        user = conn.execute("SELECT * FROM users WHERE email = ?", (email,)).fetchone()
    finally:
        conn.close()

    if not user or not check_password_hash(user["password_hash"], password):
        return jsonify({"error": "invalid email or password"}), 401
    return jsonify({"token": make_token(user["id"]), "name": user["name"]})


# ---------- ML endpoints ----------
@app.route("/api/check-url", methods=["POST"])
def api_check_url():
    data = request.get_json(silent=True) or {}
    url = (data.get("url") or "").strip()
    if not url:
        return jsonify({"error": "url is required"}), 400
    return jsonify(check_url(url))


@app.route("/api/seller-risk", methods=["POST"])
def api_seller_risk():
    data = request.get_json(silent=True) or {}
    answers = data.get("answers")
    if not isinstance(answers, dict):
        return jsonify({"error": "answers (object) is required"}), 400
    return jsonify(seller_risk(answers))


@app.route("/api/chat", methods=["POST"])
def api_chat():
    data = request.get_json(silent=True) or {}
    messages = data.get("messages")
    if not isinstance(messages, list) or not messages:
        return jsonify({"error": "messages (list) is required"}), 400
    return jsonify(analyze_chat_ml(messages))


@app.route("/api/full-check", methods=["POST"])
def api_full_check():
    data = request.get_json(silent=True) or {}
    url = (data.get("url") or "").strip()
    if not url:
        return jsonify({"error": "url is required"}), 400

    u = check_url(url)
    s = seller_risk(data.get("seller_answers") or {})

    messages = data.get("chat") or []
    c = analyze_chat_ml(messages) if messages else None
    chat_score = c["scam_chat_score"] if c else None
    f = final_risk(u["risk_score"], s["seller_score"], chat_score)

    result = {"url": u, "seller": s, "chat": c, "final": f}

    # Save to history only if the user is logged in
    uid = current_user_id()
    saved = False
    if uid:
        conn = database.get_conn()
        try:
            conn.execute(
                "INSERT INTO checks (user_id, url, final_score, final_level, result_json, created_at) "
                "VALUES (?, ?, ?, ?, ?, ?)",
                (uid, url, f["final_score"], f["final_level"],
                 json.dumps(result, ensure_ascii=False), database.now()),
            )
            conn.commit()
            saved = True
        finally:
            conn.close()
    result["saved"] = saved
    return jsonify(result)


# ---------- history ----------
@app.route("/api/history", methods=["GET"])
def history():
    uid = current_user_id()
    if not uid:
        return jsonify({"error": "login required"}), 401
    conn = database.get_conn()
    try:
        rows = conn.execute(
            "SELECT id, url, final_score, final_level, created_at FROM checks "
            "WHERE user_id = ? ORDER BY id DESC LIMIT 50", (uid,)
        ).fetchall()
    finally:
        conn.close()
    return jsonify([dict(r) for r in rows])


if __name__ == "__main__":
    app.run(debug=True, port=5000, use_reloader=False)