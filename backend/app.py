import os
import json
import logging
from flask import Flask, request, jsonify, send_from_directory, g
from backend.config import Config
from backend.database import init_db, seed_db, get_db_connection
from backend.auth import verify_telegram_auth, generate_jwt_token, require_auth, require_admin
from backend.validators import validate_user_profile_data, get_direction_from_group
from backend.ai_matcher import AIMatcher
from backend.notifier import queue_high_matches_notification, send_system_broadcast
from backend.scheduler import scheduler
from backend.bot import start_bot_polling
from backend.models import User, Notification

logger = logging.getLogger("stankinhub.app")

# Initialize SQLite database
init_db()
seed_db()

# Initialize Flask application
# Serve frontend as static files directory
app = Flask(__name__, static_folder="../frontend", static_url_path="")
app.config.from_object(Config)

# Custom CORS solution to prevent external package conflicts
@app.after_request
def add_cors_headers(response):
    response.headers["Access-Control-Allow-Origin"] = "*"
    response.headers["Access-Control-Allow-Headers"] = "Content-Type,Authorization"
    response.headers["Access-Control-Allow-Methods"] = "GET,POST,PUT,DELETE,OPTIONS"
    return response

@app.route("/api/cors-preflight", methods=["OPTIONS"])
def cors_preflight():
    return "", 204

# --- Blueprints / Route Handlers ---

# 1. Auth API
@app.route("/api/auth/telegram", methods=["POST"])
def auth_telegram():
    """Handles Telegram Login Widget callback, verifies integrity, and signs JWT."""
    data = request.json
    if not data:
        return jsonify({"error": "Пустой запрос"}), 400

    # Verify signature
    if not verify_telegram_auth(data):
        return jsonify({"error": "Ошибка верификации подписи Telegram"}), 401

    tg_id = int(data.get("id"))
    username = data.get("username")
    first_name = data.get("first_name")
    last_name = data.get("last_name")
    photo_url = data.get("photo_url")

    # Check if user already exists
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM users WHERE telegram_id = ?", (tg_id,))
    user_row = cursor.fetchone()

    is_new = False
    if not user_row:
        # Create a skeleton user (group, skills, goals must be filled during registration step)
        is_new = True
        cursor.execute("""
            INSERT INTO users (telegram_id, username, first_name, last_name, group_prefix, skills, goals, bio, telegram_photo_url, is_admin)
            VALUES (?, ?, ?, ?, '', '[]', '[]', '', ?, 0)
        """, (tg_id, username, first_name, last_name, photo_url))
        conn.commit()
        
        cursor.execute("SELECT * FROM users WHERE telegram_id = ?", (tg_id,))
        user_row = cursor.fetchone()

    conn.close()

    user = User.from_row(user_row)
    token = generate_jwt_token(user.id, user.telegram_id, user.is_admin)

    return jsonify({
        "token": token,
        "user": user.to_dict(),
        "is_new": is_new or not user.group_prefix  # User must register details if group is empty
    }), 200

@app.route("/api/auth/me", methods=["GET"])
@require_auth
def auth_me():
    """Returns profile details of the currently authenticated user."""
    return jsonify(g.current_user.to_dict()), 200


# 2. Users API
@app.route("/api/users/profile", methods=["POST"])
@require_auth
def update_profile():
    """Updates the user profile data. Validates with regex for groups."""
    data = request.json
    is_valid, err_msg = validate_user_profile_data(data)
    if not is_valid:
        return jsonify({"error": err_msg}), 400

    # Ensure details are fully updated
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("""
        UPDATE users
        SET first_name = ?,
            last_name = ?,
            group_prefix = ?,
            skills = ?,
            goals = ?,
            bio = ?
        WHERE id = ?
    """, (
        data.get("first_name"),
        data.get("last_name"),
        data.get("group_prefix"),
        json.dumps(data.get("skills")),
        json.dumps(data.get("goals")),
        data.get("bio"),
        g.current_user.id
    ))
    conn.commit()
    conn.close()

    # If first registration completed, trigger matching in background
    if not g.current_user.group_prefix:
        queue_high_matches_notification(g.current_user.id)

    return jsonify({"success": True, "message": "Профиль успешно сохранен!"}), 200

@app.route("/api/users/<int:user_id>", methods=["GET"])
@require_auth
def get_user_profile(user_id):
    """Fetches full profile of any student."""
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM users WHERE id = ?", (user_id,))
    row = cursor.fetchone()
    conn.close()

    if not row:
        return jsonify({"error": "Студент не найден"}), 404

    user = User.from_row(row)
    # Hide critical details if needed, but for student matching platform, standard info is public
    return jsonify(user.to_dict()), 200


# 3. Matches API
@app.route("/api/matches", methods=["GET"])
@require_auth
def get_matches():
    """Retrieves computed AI recommendations for the active user."""
    try:
        matches = AIMatcher.get_matches_for_user(g.current_user.id)
        return jsonify(matches), 200
    except Exception as e:
        logger.error(f"Error serving matches endpoint: {str(e)}", exc_info=True)
        return jsonify({"error": "Не удалось загрузить рекомендации"}), 500

@app.route("/api/matches/save", methods=["POST"])
@require_auth
def toggle_save_match():
    """Saves or unsaves a matched student profile."""
    data = request.json
    match_id = data.get("match_id")
    if not match_id:
        return jsonify({"error": "Не указан match_id"}), 400

    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Check if already saved
    cursor.execute("SELECT 1 FROM saved_matches WHERE user_id = ? AND match_id = ?", (g.current_user.id, match_id))
    exists = cursor.fetchone()

    saved = False
    if exists:
        cursor.execute("DELETE FROM saved_matches WHERE user_id = ? AND match_id = ?", (g.current_user.id, match_id))
        message = "Совпадение удалено из сохраненных"
    else:
        cursor.execute("INSERT INTO saved_matches (user_id, match_id) VALUES (?, ?)", (g.current_user.id, match_id))
        message = "Совпадение успешно сохранено"
        saved = True

    conn.commit()
    conn.close()

    return jsonify({"success": True, "saved": saved, "message": message}), 200

@app.route("/api/matches/saved", methods=["GET"])
@require_auth
def get_saved_matches():
    """Fetches all saved matches for the active user."""
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT u.* FROM saved_matches s
        JOIN users u ON s.match_id = u.id
        WHERE s.user_id = ?
        ORDER BY s.saved_at DESC
    """, (g.current_user.id,))
    rows = cursor.fetchall()
    conn.close()

    saved_users = [User.from_row(r).to_dict() for r in rows]
    return jsonify(saved_users), 200


# 4. Explore/Search API
@app.route("/api/explore", methods=["GET"])
@require_auth
def explore_students():
    """Allows search/filter across the database by name, skills, and Stankin direction."""
    q = request.args.get("query", "").strip()
    direction = request.args.get("direction", "").strip().upper()
    skill = request.args.get("skill", "").strip()

    conn = get_db_connection()
    cursor = conn.cursor()
    
    query_str = "SELECT * FROM users WHERE id != ?"
    params = [g.current_user.id]

    if q:
        query_str += " AND (first_name LIKE ? OR last_name LIKE ? OR bio LIKE ?)"
        params.extend([f"%{q}%", f"%{q}%", f"%{q}%"])

    if direction:
        query_str += " AND group_prefix LIKE ?"
        params.append(f"{direction}%")

    if skill:
        query_str += " AND skills LIKE ?"
        params.append(f"%{skill}%")

    cursor.execute(query_str, params)
    rows = cursor.fetchall()
    conn.close()

    results = [User.from_row(r).to_dict() for r in rows]
    return jsonify(results), 200


# 5. Notifications API
@app.route("/api/notifications", methods=["GET"])
@require_auth
def get_notifications():
    """Gets list of system & match notifications."""
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM notifications WHERE user_id = ? ORDER BY created_at DESC", (g.current_user.id,))
    rows = cursor.fetchall()
    conn.close()

    notifications = [Notification.from_row(r).to_dict() for r in rows]
    return jsonify(notifications), 200

@app.route("/api/notifications/<int:notif_id>/read", methods=["POST"])
@require_auth
def mark_notification_read(notif_id):
    """Marks a notification as read."""
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("UPDATE notifications SET is_read = 1 WHERE id = ? AND user_id = ?", (notif_id, g.current_user.id))
    conn.commit()
    conn.close()
    return jsonify({"success": True}), 200


# 6. Admin API
@app.route("/api/admin/stats", methods=["GET"])
@require_auth
@require_admin
def admin_stats():
    """Computes admin dashboard telemetry."""
    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute("SELECT COUNT(*) FROM users")
    total_users = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(*) FROM matches_cache")
    total_matches = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(*) FROM reports")
    total_reports = cursor.fetchone()[0]

    # Directions distribution
    cursor.execute("SELECT group_prefix FROM users")
    prefixes = [r[0] for r in cursor.fetchall() if r[0]]
    directions = {"И": 0, "М": 0, "А": 0, "К": 0, "Э": 0}
    for p in prefixes:
        letter = p[0].upper()
        if letter in directions:
            directions[letter] += 1

    conn.close()

    return jsonify({
        "total_users": total_users,
        "total_matches": total_matches,
        "total_reports": total_reports,
        "directions_distribution": directions
    }), 200

@app.route("/api/admin/users", methods=["GET"])
@require_auth
@require_admin
def admin_users():
    """Lists all users for dashboard management."""
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM users ORDER BY created_at DESC")
    rows = cursor.fetchall()
    conn.close()
    return jsonify([User.from_row(r).to_dict() for r in rows]), 200

@app.route("/api/admin/broadcast", methods=["POST"])
@require_auth
@require_admin
def admin_broadcast():
    """Broadcasts a global message via Telegram bot and in-app system."""
    data = request.json
    title = data.get("title", "Объявление СтанкинHub")
    message = data.get("message")
    
    if not message:
        return jsonify({"error": "Сообщение не может быть пустым"}), 400

    send_system_broadcast(title, message)
    return jsonify({"success": True, "message": "Рассылка запущена"}), 200


# --- Frontend Static Files Router ---

@app.route("/")
def serve_index():
    return send_from_directory(app.static_folder, "index.html")

@app.route("/<path:path>")
def serve_static(path):
    # Route for fallback HTML pages (like login, profile) without extensions
    if not os.path.splitext(path)[1]:
        html_file = f"{path}.html"
        if os.path.exists(os.path.join(app.static_folder, html_file)):
            return send_from_directory(app.static_folder, html_file)
    return send_from_directory(app.static_folder, path)

# --- Background Services Initialization ---

# Start Scheduler
scheduler.start()

# Start Telegram Bot Polling
start_bot_polling()

if __name__ == "__main__":
    app.run(host=Config.HOST, port=Config.PORT, debug=Config.DEBUG)
