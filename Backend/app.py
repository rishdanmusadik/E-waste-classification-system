"""Flask application for the E-Waste Intelligence System (local academic demo)."""
import os
import re
import secrets
import sqlite3
from pathlib import Path
from threading import Lock
from functools import wraps

from flask import Flask, request, jsonify, redirect, url_for, session, send_from_directory
from werkzeug.security import generate_password_hash, check_password_hash
from dotenv import load_dotenv
from authlib.integrations.flask_client import OAuth
from PIL import Image, ImageOps, UnidentifiedImageError
import numpy as np

from database import get_db, create_tables
from materials_data import materials_map
from material_prices import material_prices

BASE = Path(__file__).resolve().parent
FRONTEND = BASE.parent / "Frontend"
load_dotenv(BASE.parent / ".env")
app = Flask(__name__, static_folder=None)
app.config.update(
    SECRET_KEY=os.getenv("FLASK_SECRET_KEY") or secrets.token_hex(32),
    MAX_CONTENT_LENGTH=11 * 1024 * 1024,
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE="Lax",
    SESSION_COOKIE_SECURE=os.getenv("COOKIE_SECURE", "false").lower() == "true",
)
Image.MAX_IMAGE_PIXELS = 16_000_000
create_tables()

CLASSES = ["Battery", "Keyboard", "Microwave", "Mobile", "Mouse", "PCB",
           "Player", "Printer", "Television", "Washing Machine"]
KEYWORDS = ("mouse", "keyboard", "laptop", "computer", "monitor", "screen",
            "television", "phone", "printer", "microwave", "washing_machine",
            "speaker", "remote_control", "router", "modem", "radio", "camera")
oauth = OAuth(app)
google_id = os.getenv("GOOGLE_CLIENT_ID")
google_secret = os.getenv("GOOGLE_CLIENT_SECRET")
google = None
if google_id and google_secret:
    google = oauth.register(
        name="google", client_id=google_id, client_secret=google_secret,
        server_metadata_url="https://accounts.google.com/.well-known/openid-configuration",
        client_kwargs={"scope": "openid email profile"},
    )

@app.before_request
def protect_mutations():
    # Same-origin frontend only. Custom header prevents cross-site form submissions.
    if request.method == "POST":
        origin = request.headers.get("Origin")
        if (origin and origin != request.host_url.rstrip("/")) or request.headers.get("X-Requested-With") != "XMLHttpRequest":
            return jsonify(error="Invalid request origin."), 403

@app.after_request
def security_headers(response):
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "same-origin"
    response.headers["Cache-Control"] = "no-store"
    return response

@app.errorhandler(413)
def too_large(_):
    return jsonify(error="Image must be under 10 MB."), 413

def login_required(fn):
    @wraps(fn)
    def wrapped(*args, **kwargs):
        if not session.get("user_id"):
            return jsonify(error="Please log in first."), 401
        return fn(*args, **kwargs)
    return wrapped

@app.get("/")
def home():
    return redirect("/index.html" if session.get("user_id") else "/login.html")

@app.get("/login.html")
def login_page():
    return send_from_directory(FRONTEND, "login.html")

@app.get("/index.html")
def index_page():
    if not session.get("user_id"):
        return redirect("/login.html")
    return send_from_directory(FRONTEND, "index.html")

@app.get("/<filename>")
def frontend_asset(filename):
    if filename not in {"styles.css", "login-styles.css", "script.js", "login-script.js"}:
        return "", 404
    return send_from_directory(FRONTEND, filename)

def fields():
    data = request.get_json(silent=True)
    return data if isinstance(data, dict) else {}

def text_field(data, key):
    value = data.get(key, "")
    return value if isinstance(value, str) else ""

def start_session(user_id):
    session.clear()
    session["user_id"] = user_id

@app.post("/signup")
def signup():
    data = fields()
    name = text_field(data, "name").strip()
    email = text_field(data, "email").strip().lower()
    password = text_field(data, "password")
    if not (1 <= len(name) <= 100 and len(email) <= 254 and re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", email) and 8 <= len(password) <= 128):
        return jsonify(error="Provide a valid name, email and password (8–128 characters)."), 400
    try:
        with get_db() as conn:
            cursor = conn.execute("INSERT INTO users(name,email,password) VALUES(?,?,?)",
                                  (name, email, generate_password_hash(password)))
            user_id = cursor.lastrowid
    except sqlite3.IntegrityError:
        return jsonify(error="Unable to register this email."), 409
    start_session(user_id)
    return jsonify(message="Account created.")

@app.post("/login")
def login():
    data = fields()
    email = text_field(data, "email").strip().lower()
    password = text_field(data, "password")
    if len(password) > 128 or len(email) > 254:
        return jsonify(error="Invalid email or password."), 401
    with get_db() as conn:
        user = conn.execute("SELECT * FROM users WHERE email=?", (email,)).fetchone()
    stored = user["password"] if user else ""
    # Do not accept old plaintext passwords or OAuth-only accounts.
    if not isinstance(stored, str) or not stored.startswith(("scrypt:", "pbkdf2:")) or not check_password_hash(stored, password):
        return jsonify(error="Invalid email or password."), 401
    start_session(user["id"])
    return jsonify(message="Login successful.")

@app.post("/logout")
def logout():
    session.clear()
    return jsonify(message="Logged out.")

@app.get("/auth/status")
def auth_status():
    return jsonify(logged_in=bool(session.get("user_id")), google_enabled=google is not None)

@app.get("/login/google")
def login_google():
    if google is None:
        return redirect("/login.html?oauth=disabled")
    return google.authorize_redirect(url_for("authorize_google", _external=True))

@app.get("/authorize/google")
def authorize_google():
    if google is None:
        return redirect("/login.html?oauth=disabled")
    try:
        token = google.authorize_access_token()
        info = token.get("userinfo") or {}
        if info.get("email_verified") is not True or not info.get("sub") or not info.get("email"):
            return redirect("/login.html?oauth=failed")
        email = info["email"].lower()
        marker = "google:" + info["sub"]
        with get_db() as conn:
            user = conn.execute("SELECT * FROM users WHERE email=?", (email,)).fetchone()
            if user:
                # Never silently link Google to a pre-existing password account.
                if user["password"] != marker:
                    return redirect("/login.html?oauth=collision")
                user_id = user["id"]
            else:
                user_id = conn.execute("INSERT INTO users(name,email,password) VALUES(?,?,?)",
                                       (info.get("name") or email, email, marker)).lastrowid
        start_session(user_id)
        return redirect("/index.html")
    except Exception:
        app.logger.warning("Google sign-in failed.")
        return redirect("/login.html?oauth=failed")

_model = None
_general = None
_model_lock = Lock()

def classify(img):
    global _model, _general
    from tensorflow.keras.models import load_model
    from tensorflow.keras.applications.mobilenet_v2 import MobileNetV2, preprocess_input, decode_predictions
    pixels = np.expand_dims(np.asarray(img.resize((224, 224), Image.Resampling.NEAREST), dtype=np.float32), 0)
    with _model_lock:
        if _model is None:
            _model = load_model(BASE / "ewaste_model.h5", compile=False)
        if _general is None:
            _general = MobileNetV2(weights="imagenet")
        pred = _model.predict(pixels / 255.0, verbose=0)[0]
        if len(pred) != len(CLASSES):
            raise ValueError("Unexpected model output")
        general_pred = _general.predict(preprocess_input(pixels.copy()), verbose=0)
    label = decode_predictions(general_pred, top=1)[0][0][1].lower()
    confidence = float(np.max(pred)) * 100
    category = CLASSES[int(np.argmax(pred))]
    # Preserved original heuristic. It is not a validated out-of-distribution detector.
    if not any(key in label for key in KEYWORDS) and confidence < 60:
        category = "Not an E-Waste Item"
    return category, round(confidence, 2)

@app.post("/predict")
@login_required
def predict():
    uploaded = request.files.get("image")
    if not uploaded or not uploaded.filename:
        return jsonify(error="Choose a JPG or PNG image."), 400
    # Decode and validate in memory; no user-controlled file paths or persistent uploads.
    raw = uploaded.stream.read(10 * 1024 * 1024 + 1)
    if not raw or len(raw) > 10 * 1024 * 1024:
        return jsonify(error="Image must be under 10 MB."), 400
    from io import BytesIO
    try:
        with Image.open(BytesIO(raw)) as image:
            if image.format not in {"JPEG", "PNG"} or image.width * image.height > 16_000_000:
                return jsonify(error="Use a JPG or PNG image up to 16 megapixels."), 400
            image.load()
            img = ImageOps.exif_transpose(image).convert("RGB")
    except (UnidentifiedImageError, OSError, ValueError, Image.DecompressionBombError):
        return jsonify(error="Invalid or unsupported image."), 400
    try:
        category, confidence = classify(img)
    except Exception:
        app.logger.exception("Model prediction failed")
        return jsonify(error="Model unavailable. Check the backend setup and model file."), 503
    if category == "Not an E-Waste Item":
        return jsonify(category=category, confidence=confidence, materials=[],
                       estimated_value=None, recommendations=[])
    materials = materials_map.get(category, {})
    # Original weighted-reference formula, not a measured device resale value.
    value = round(sum(percent / 100 * material_prices[m] for m, percent in materials.items() if m in material_prices), 2) if materials else None
    return jsonify(
        category=category, confidence=confidence, materials=list(materials),
        estimated_value=value, condition="Not assessed",
        recommendations=[
            {"name": "Recycle through an authorized e-waste collection center.", "link": ""},
            {"name": "Check current acceptance requirements before visiting.", "link": ""},
        ],
    )

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=False)
