# flask_backend/items.py
from flask import Blueprint, request, jsonify, current_app, send_from_directory
from db import cursor, db
import os
from werkzeug.utils import secure_filename
import datetime

items_bp = Blueprint("items_bp", __name__)

ALLOWED_EXT = {"png", "jpg", "jpeg", "gif"}

def allowed(filename):
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXT

# Add item
@items_bp.route("/add", methods=["POST"])
def add_item():
    if 'image' not in request.files:
        return jsonify({"error": "Image required"}), 400
    image = request.files['image']
    if image.filename == "" or not allowed(image.filename):
        return jsonify({"error": "Invalid image"}), 400

    filename = secure_filename(f"{int(datetime.datetime.utcnow().timestamp())}_{image.filename}")
    path = os.path.join(current_app.config['UPLOAD_FOLDER'], filename)
    image.save(path)

    form = request.form
    t = form.get("type")
    category = form.get("category")
    item_name = form.get("item_name")
    description = form.get("description")
    location = form.get("location")
    contact = form.get("contact")
    lost_by = form.get("lost_by")  # name of user who reports

    cursor.execute(
        """INSERT INTO items (type, category, item_name, description, location, contact, image, lost_by)
           VALUES (%s,%s,%s,%s,%s,%s,%s,%s)""",
        (t, category, item_name, description, location, contact, filename, lost_by)
    )
    db.commit()
    return jsonify({"message": "Item added successfully!"})

# Update item by finder
@items_bp.route("/update/<int:item_id>", methods=["POST"])
def update_item(item_id):
    data = request.json
    found_by = data.get("found_by")
    meet_time = data.get("meet_time")
    meet_location = data.get("meet_location")

    cursor.execute(
        """UPDATE items SET found_by=%s, meet_time=%s, meet_location=%s 
           WHERE id=%s""",
        (found_by, meet_time, meet_location, item_id)
    )
    db.commit()
    return jsonify({"message": "Item updated by finder successfully!"})

# Mark as received
@items_bp.route("/received/<int:item_id>", methods=["POST"])
def mark_received(item_id):
    cursor.execute("DELETE FROM items WHERE id=%s", (item_id,))
    db.commit()
    return jsonify({"message": "Item marked as received and removed from list!"})

# Get all active items
@items_bp.route("/all", methods=["GET"])
def all_items():
    cursor.execute("SELECT * FROM items ORDER BY created_at DESC")
    rows = cursor.fetchall()
    for r in rows:
        r['image_url'] = f"{request.url_root}items/uploads/{r['image']}"
        # Default empty values if None
        r['lost_by'] = r.get('lost_by') or "Unknown"
        r['found_by'] = r.get('found_by') or "Not yet found"
        r['meet_time'] = r.get('meet_time') or "-"
        r['meet_location'] = r.get('meet_location') or "-"
    return jsonify(rows)

# Serve uploaded images
@items_bp.route('/uploads/<path:filename>')
def uploaded_file(filename):
    return send_from_directory(current_app.config['UPLOAD_FOLDER'], filename)

@items_bp.route("/all_data", methods=["GET"])
def all_data():
    cursor.execute("SELECT * FROM items ORDER BY created_at DESC")
    rows = cursor.fetchall()
    for r in rows:
        r['image_url'] = f"{request.url_root}items/uploads/{r['image']}"
    return jsonify(rows)

@items_bp.route("/all_users", methods=["GET"])
def all_users():
    cursor.execute("SELECT * FROM users ORDER BY created_at DESC")
    users = cursor.fetchall()
    return jsonify(users)
