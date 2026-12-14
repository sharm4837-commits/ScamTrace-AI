import io
import json
import os
import sys

BACKEND_DIR = os.path.dirname(os.path.abspath(__file__))
ML_DIR = os.path.join(BACKEND_DIR, "..", "ml_model")
sys.path.insert(0, BACKEND_DIR)
sys.path.insert(0, ML_DIR)

from flask import Flask, request, jsonify, send_file
from flask_cors import CORS
from itsdangerous import URLSafeTimedSerializer, BadSignature, SignatureExpired
from werkzeug.security import generate_password_hash, check_password_hash

import database  # imported before chdir so DB path stays correct
import hashing
from complaint_pdf import build_pdf, reference_no

from urllib.parse import urlparse


def domain_of(url):
    u = url.strip()
    if not u.startswith(("http://", "https://")):
        u = "http://" + u
    return urlparse(u).netloc.lower().removeprefix("www.")


def _upsert_hash(conn, kind, h):
    row = conn.execute("SELECT report_count FROM identifier_reports WHERE hash = ?", (h,)).fetchone()
    if row:
        conn.execute("UPDATE identifier_reports SET report_count = report_count + 1, last_seen = ? WHERE hash = ?",
                     (database.now(), h))
    else:
        conn.execute("INSERT INTO identifier_reports (hash, kind, report_count, first_seen, last_seen) "
                     "VALUES (?, ?, 1, ?, ?)", (h, kind, database.now(), database.now()))


def record_report(kind, value):
    """A victim-confirmed sighting (called only from a saved complaint). 'value' may hold
    several identifiers (a phone AND a UPI id); each is recorded separately."""
    conn = database.get_conn()
    try:
        if kind == "domain":
            h = hashing.hash_identifier("domain", value)
            if h:
                _upsert_hash(conn, "domain", h)
        else:
            for tok in hashing.tokens_of(value):
                _upsert_hash(conn, kind, hashing.hash_token(kind, tok))
        conn.commit()
    finally:
        conn.close()


def lookup_reports(kind, value):
    """Read-only: the highest prior-report count among the identifiers found in 'value'."""
    conn = database.get_conn()
    try:
        if kind == "domain":
            h = hashing.hash_identifier("domain", value)
            hashes = [h] if h else []
        else:
            hashes = [hashing.hash_token(kind, tok) for tok in hashing.tokens_of(value)]
        best = 0
        for h in hashes:
            row = conn.execute("SELECT report_count FROM identifier_reports WHERE hash = ?", (h,)).fetchone()
            if row:
                best = max(best, row["report_count"])
        return best
    finally:
        conn.close()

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

    # Read-only lookup: has this domain or contact been named in an earlier victim's
    # complaint? Never an accusation, just a count of prior reports.
    contact = (data.get("seller_contact") or "").strip()
    community = {
        "domain_reports": lookup_reports("domain", domain_of(url)),
        "contact_reports": lookup_reports("phone_or_upi", contact) if contact else 0,
    }

    result = {"url": u, "seller": s, "chat": c, "final": f, "community": community}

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


# ---------- complaints ----------
STATUSES = ["Draft", "Filed on cybercrime.gov.in", "Bank informed", "Resolved"]


def complaint_to_dict(row):
    d = dict(row)
    d["reference"] = reference_no(d["id"], d["created_at"])
    return d


@app.route("/api/complaints", methods=["POST"])
def create_complaint():
    uid = current_user_id()
    if not uid:
        return jsonify({"error": "login required"}), 401
    data = request.get_json(silent=True) or {}
    name = (data.get("victim_name") or "").strip()
    url = (data.get("website_url") or "").strip()
    desc = (data.get("description") or "").strip()
    try:
        amount = float(data.get("amount"))
        if amount < 0:
            raise ValueError
    except (TypeError, ValueError):
        return jsonify({"error": "amount must be a number"}), 400
    if not name or not url or not desc:
        return jsonify({"error": "name, website link and description are required"}), 400
    if len(desc) > 3000:
        return jsonify({"error": "description is too long (max 3000 characters)"}), 400

    conn = database.get_conn()
    try:
        cur = conn.execute(
            "INSERT INTO complaints (user_id, victim_name, website_url, seller_contact, amount, payment_date, "
            "payment_app, utr, description, status, created_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 'Draft', ?)",
            (uid, name[:120], url[:500], (data.get("seller_contact") or "")[:200], amount,
             (data.get("payment_date") or "")[:40], (data.get("payment_app") or "")[:60],
             (data.get("utr") or "")[:60], desc, database.now()),
        )
        conn.commit()
        row = conn.execute("SELECT * FROM complaints WHERE id = ?", (cur.lastrowid,)).fetchone()
    finally:
        conn.close()

    # A saved complaint is a victim-confirmed sighting, so it feeds the shared,
    # hashed identifier list other users' checks are matched against.
    record_report("domain", domain_of(url))
    if data.get("seller_contact"):
        record_report("phone_or_upi", data.get("seller_contact"))

    return jsonify(complaint_to_dict(row)), 201


@app.route("/api/complaints", methods=["GET"])
def list_complaints():
    uid = current_user_id()
    if not uid:
        return jsonify({"error": "login required"}), 401
    conn = database.get_conn()
    try:
        rows = conn.execute("SELECT * FROM complaints WHERE user_id = ? ORDER BY id DESC LIMIT 50", (uid,)).fetchall()
    finally:
        conn.close()
    return jsonify([complaint_to_dict(r) for r in rows])


def own_complaint(conn, cid, uid):
    return conn.execute("SELECT * FROM complaints WHERE id = ? AND user_id = ?", (cid, uid)).fetchone()


@app.route("/api/complaints/<int:cid>", methods=["PATCH"])
def update_complaint(cid):
    uid = current_user_id()
    if not uid:
        return jsonify({"error": "login required"}), 401
    data = request.get_json(silent=True) or {}
    status = data.get("status")
    if status is not None and status not in STATUSES:
        return jsonify({"error": "invalid status"}), 400
    conn = database.get_conn()
    try:
        row = own_complaint(conn, cid, uid)
        if not row:
            return jsonify({"error": "not found"}), 404
        conn.execute("UPDATE complaints SET status = ?, portal_ref = ? WHERE id = ?",
                     (status or row["status"], (data.get("portal_ref") or row["portal_ref"] or "")[:80], cid))
        conn.commit()
        row = own_complaint(conn, cid, uid)
    finally:
        conn.close()
    return jsonify(complaint_to_dict(row))


@app.route("/api/complaints/<int:cid>/pdf", methods=["GET"])
def complaint_pdf(cid):
    uid = current_user_id()
    if not uid:
        return jsonify({"error": "login required"}), 401
    conn = database.get_conn()
    try:
        row = own_complaint(conn, cid, uid)
    finally:
        conn.close()
    if not row:
        return jsonify({"error": "not found"}), 404
    pdf = build_pdf(dict(row))
    return send_file(io.BytesIO(pdf), mimetype="application/pdf", as_attachment=True,
                     download_name="complaint_%s.pdf" % reference_no(row["id"], row["created_at"]))


if __name__ == "__main__":
    app.run(debug=True, port=5000, use_reloader=False)
