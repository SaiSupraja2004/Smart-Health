from flask import Flask, render_template, jsonify, request, send_from_directory
from functools import wraps
import jwt
import datetime
import requests
import joblib
import numpy as np
import json
import sqlite3
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
app.config['SECRET_KEY'] = 'your-secret-key'


# ==============================
# 🔧 DATABASE SETUP (SQLite)
# ==============================
def init_db():
    conn = sqlite3.connect("symptocare.db")
    cur = conn.cursor()

    cur.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            email TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL
        )
    """)

    conn.commit()
    conn.close()

init_db()


# ==============================
# 🧠 Load ML Model & Symptoms
# ==============================
model = joblib.load("model/disease_prediction_model.pkl")
symptom_list = joblib.load("model/symptom_list.pkl")


# ==============================
# 📄 Load Precautions JSON
# ==============================
with open("precautions/precautions.json", "r") as f:
    precautions_data = json.load(f)


# ==============================
# 🔐 Auth: JWT Token Middleware
# ==============================
def token_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        token = request.headers.get("Authorization")

        if not token:
            return jsonify({"message": "Token missing"}), 401

        try:
            token = token.split(" ")[1]
            jwt.decode(token, app.config["SECRET_KEY"], algorithms=["HS256"])
        except Exception as e:
            print("TOKEN ERROR:", e)
            return jsonify({"message": "Invalid or expired token"}), 401

        return f(*args, **kwargs)
    return decorated


# ==============================
# 🔑 REGISTER USER (SQLite)
# ==============================
@app.route("/register", methods=["POST"])
def register_post():
    data = request.get_json() or {}
    email = (data.get("email") or "").strip().lower()
    password = (data.get("password") or "").strip()

    if not email or not password:
        return jsonify({"message": "Missing email or password"}), 400

    hashed_pw = generate_password_hash(password)

    conn = sqlite3.connect("symptocare.db")
    cur = conn.cursor()
    try:
        cur.execute("INSERT INTO users (email, password) VALUES (?, ?)", (email, hashed_pw))
        conn.commit()
    except sqlite3.IntegrityError:
        conn.close()
        return jsonify({"message": "Email already registered"}), 400
    except Exception as e:
        conn.close()
        print("Register DB error:", e)
        return jsonify({"message": "Registration failed"}), 500

    conn.close()
    return jsonify({"success": True, "message": "Registration successful"}), 201


# ==============================
# 🔑 LOGIN USER (SQLite)
# ==============================
@app.route("/login", methods=["POST"])
def login_post():
    data = request.get_json() or {}
    email = (data.get("email") or "").strip().lower()
    password = (data.get("password") or "").strip()

    if not email or not password:
        return jsonify({"message": "Missing email or password"}), 400

    conn = sqlite3.connect("symptocare.db")
    cur = conn.cursor()
    cur.execute("SELECT password FROM users WHERE email = ?", (email,))
    row = cur.fetchone()
    conn.close()

    if not row:
        return jsonify({"message": "Invalid login"}), 401

    stored_hash = row[0]
    if not check_password_hash(stored_hash, password):
        return jsonify({"message": "Invalid login"}), 401

    token = jwt.encode(
        {"email": email, "exp": datetime.datetime.utcnow() + datetime.timedelta(hours=24)},
        app.config["SECRET_KEY"],
        algorithm="HS256"
    )
    return jsonify({"success": True, "token": token})
# ==============================
# 🧠 DISEASE PREDICTION
# ==============================
@app.route("/predict-disease", methods=["POST"])
@token_required
def predict_disease():
    data = request.get_json()
    symptoms = data.get("symptoms", [])

    input_vector = [1 if s in symptoms else 0 for s in symptom_list]
    prediction = model.predict([input_vector])[0]

    return jsonify({"disease": prediction})


# ==============================
# 🧠 GET PRECAUTIONS (JSON)
# ==============================
# app.py — public precautions lookup (no token required)
@app.route("/precautions", methods=["POST"])
def precautions_lookup():
    data = request.get_json() or {}
    disease = (data.get("disease") or "").strip().lower()
    if not disease:
        return jsonify({"error": "Please provide a disease name."}), 400

    # precautions_data loaded earlier (keys normalized to lowercase)
    info = precautions_data.get(disease)
    if info:
        return jsonify(info)
    else:
        return jsonify({
            "precautions": [
                "No detailed precautions found for this disease in the local dataset.",
                "Please consult a healthcare professional for personalized advice."
            ],
            "disclaimer": "These precautions are general advice and do not replace professional medical consultation."
        })


# ==============================
# 🌍 Hospital + Medical Shops
# ==============================
@app.route("/find-hospitals", methods=["GET"])
@token_required
def find_hospitals():
    city = request.args.get("city")
    if not city:
        return jsonify({"error": "City required"}), 400

    try:
        geo = requests.get(
            f"https://nominatim.openstreetmap.org/search?q={city}&format=json",
            headers={"User-Agent": "SymptoCare"},
        ).json()

        if not geo:
            return jsonify({"results": []})

        lat, lon = geo[0]["lat"], geo[0]["lon"]

        overpass = requests.get(
            f"https://overpass-api.de/api/interpreter?data=[out:json];node['amenity'='hospital'](around:5000,{lat},{lon});out;",
            headers={"User-Agent": "SymptoCare"},
        ).json()

        hospitals = [
            {"name": n["tags"].get("name","Unnamed"), "lat": n["lat"], "lon": n["lon"]}
            for n in overpass.get("elements", [])
        ]

        return jsonify({"results": hospitals})

    except Exception as e:
        print(e)
        return jsonify({"error": "Failed"}), 500


@app.route("/find-medicalshops", methods=["GET"])
@token_required
def find_medicalshops():
    city = request.args.get("city")
    if not city:
        return jsonify({"error": "City required"}), 400

    try:
        geo = requests.get(
            f"https://nominatim.openstreetmap.org/search?q={city}&format=json",
            headers={"User-Agent": "SymptoCare"},
        ).json()

        if not geo:
            return jsonify({"results": []})

        lat, lon = geo[0]["lat"], geo[0]["lon"]

        overpass = requests.get(
            f"https://overpass-api.de/api/interpreter?data=[out:json];node['amenity'='pharmacy'](around:5000,{lat},{lon});out;",
            headers={"User-Agent": "SymptoCare"},
        ).json()

        shops = [
            {"name": n["tags"].get("name","Unnamed"), "lat": n["lat"], "lon": n["lon"]}
            for n in overpass.get("elements", [])
        ]

        return jsonify({"results": shops})

    except:
        return jsonify({"error": "Failed"}), 500


# ==============================
# 🌐 PAGES (Render Templates)
# ==============================
@app.route("/")
def home():
    return render_template("index.html")


@app.route("/login")
def login_page():
    return render_template("login.html")


@app.route("/register")
def register_page():
    return render_template("register.html")


@app.route("/predict")
def predict_page():
    return render_template("predict.html")


@app.route("/hospitals")
def hospitals_page():
    return render_template("hospitals.html")


@app.route("/shops")
def shops_page():
    return render_template("shops.html")


@app.route("/precautions")
def precautions_page():
    return render_template("precautions.html")


# ==============================
# STATIC FILES
# ==============================
@app.route('/static/<path:filename>')
def serve_static(filename):
    return send_from_directory("static", filename)


# ==============================
# RUN APP
# ==============================
if __name__ == "__main__":
    app.run(debug=True)
