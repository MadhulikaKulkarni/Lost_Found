# flask_backend/auth.py
from flask import Blueprint, request, jsonify
from db import cursor, db
import re, bcrypt, jwt, os, datetime, smtplib
from email.message import EmailMessage

auth_bp = Blueprint("auth_bp", __name__)
JWT_SECRET = os.getenv("SECRET_KEY", "secret123")

COLLEGE_DOMAIN = "@moderncoe.edu.in"

EMAIL_ADDRESS = "your_email@gmail.com"        # Replace with your Gmail
EMAIL_PASSWORD = "your_app_password"          # Replace with your Gmail App Password

def make_token(user_id):
    payload = {"user_id": user_id, "exp": datetime.datetime.utcnow() + datetime.timedelta(days=7)}
    return jwt.encode(payload, JWT_SECRET, algorithm="HS256")

def send_email(to_email, otp):
    msg = EmailMessage()
    msg['Subject'] = 'Lost & Found OTP'
    msg['From'] = EMAIL_ADDRESS
    msg['To'] = to_email
    msg.set_content(f'Your OTP for Lost & Found Portal is: {otp}')

    with smtplib.SMTP_SSL('smtp.gmail.com', 465) as smtp:
        smtp.login(EMAIL_ADDRESS, EMAIL_PASSWORD)
        smtp.send_message(msg)

@auth_bp.route("/send_otp", methods=["POST"])
def send_otp():
    data = request.json or {}
    email = data.get("email", "").strip().lower()
    
    if not email.endswith(COLLEGE_DOMAIN):
        return jsonify({"error":"Email must end with @moderncoe.edu.in"}), 400

    import random
    otp = f"{random.randint(100000,999999)}"
    expires = datetime.datetime.utcnow() + datetime.timedelta(minutes=10)

    # Upsert user with OTP
    cursor.execute("SELECT id FROM users WHERE email=%s", (email,))
    user = cursor.fetchone()
    if user:
        cursor.execute("UPDATE users SET otp=%s, otp_expires=%s WHERE id=%s", (otp, expires, user['id']))
    else:
        cursor.execute("INSERT INTO users (email, otp, otp_expires) VALUES (%s,%s,%s)", (email, otp, expires))
    db.commit()

    # Send OTP email
    try:
        send_email(email, otp)
    except Exception as e:
        return jsonify({"error": f"Failed to send email: {str(e)}"}), 500

    return jsonify({"message":"OTP sent to your email successfully!"})

@auth_bp.route("/verify_otp", methods=["POST"])
def verify_otp():
    data = request.json or {}
    email = data.get("email","").strip().lower()
    otp = data.get("otp","").strip()
    username = data.get("username","").strip()
    password = data.get("password","").strip()

    cursor.execute("SELECT * FROM users WHERE email=%s", (email,))
    user = cursor.fetchone()
    if not user or not user.get("otp"):
        return jsonify({"error":"No OTP requested for this email"}), 400

    if user['otp'] != otp:
        return jsonify({"error":"Invalid OTP"}), 400

    if user['otp_expires'] and user['otp_expires'] < datetime.datetime.utcnow():
        return jsonify({"error":"OTP expired"}), 400

    hashed = None
    if username and password:
        hashed = bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()

    # Update user: set verified and username/password if provided
    if hashed:
        cursor.execute("UPDATE users SET verified=1, username=%s, password=%s, otp=NULL, otp_expires=NULL WHERE email=%s",
                       (username, hashed, email))
    else:
        cursor.execute("UPDATE users SET verified=1, otp=NULL, otp_expires=NULL WHERE email=%s", (email,))
    db.commit()

    cursor.execute("SELECT id FROM users WHERE email=%s", (email,))
    user = cursor.fetchone()
    token = make_token(user['id'])
    return jsonify({"message":"Verified","token": token})

@auth_bp.route("/login", methods=["POST"])
def login():
    data = request.json or {}
    username = data.get("username","")
    password = data.get("password","")

    cursor.execute("SELECT * FROM users WHERE username=%s", (username,))
    user = cursor.fetchone()
    if not user or not user.get("password"):
        return jsonify({"error":"Invalid credentials"}), 400

    if not bcrypt.checkpw(password.encode(), user['password'].encode()):
        return jsonify({"error":"Invalid credentials"}), 400

    token = make_token(user['id'])
    return jsonify({"message":"Logged in","token": token})
