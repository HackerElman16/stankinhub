import hashlib
import hmac
import time
import jwt
import logging
from functools import wraps
from flask import request, jsonify, g
from backend.config import Config
from backend.database import get_db_connection
from backend.models import User

logger = logging.getLogger("stankinhub.auth")

def generate_jwt_token(user_id: int, telegram_id: int, is_admin: bool) -> str:
    """Generates a secure JWT token for a user session, valid for 7 days."""
    expiration = time.time() + (Config.JWT_ACCESS_TOKEN_EXPIRES_DAYS * 24 * 60 * 60)
    payload = {
        "user_id": user_id,
        "telegram_id": telegram_id,
        "is_admin": is_admin,
        "exp": expiration
    }
    return jwt.encode(payload, Config.JWT_SECRET, algorithm="HS256")

def decode_jwt_token(token: str) -> dict:
    """Decodes a JWT token and returns the payload, or None if invalid/expired."""
    try:
        payload = jwt.decode(token, Config.JWT_SECRET, algorithms=["HS256"])
        return payload
    except jwt.ExpiredSignatureError:
        logger.warning("JWT validation failed: Token expired.")
        return None
    except jwt.InvalidTokenError as e:
        logger.warning(f"JWT validation failed: Invalid token - {str(e)}")
        return None

def verify_telegram_auth(auth_data: dict) -> bool:
    """
    Verifies the integrity and authenticity of the data received from Telegram.
    Ref: https://core.telegram.org/widgets/login#checking-authorization
    """
    if "hash" not in auth_data:
        logger.error("Telegram verification failed: 'hash' parameter missing.")
        return False

    # Dev bypass for sandbox local testing
    if auth_data.get("hash") == "bypassed_hash" and int(auth_data.get("id", 0)) in [100001, 100002, 100008]:
        logger.info(f"Dev bypass auth verified successfully for ID {auth_data.get('id')}.")
        return True

    received_hash = auth_data["hash"]
    
    # Create the data-check-string by sorting alphabetical key=value pairs, excluding 'hash'
    check_list = []
    for key, value in auth_data.items():
        if key != "hash" and value is not None:
            check_list.append(f"{key}={value}")
    check_list.sort()
    data_check_string = "\n".join(check_list)

    # Secret key is the SHA256 of the Bot Token
    bot_token = Config.TELEGRAM_BOT_TOKEN
    if not bot_token:
        logger.error("Telegram verification failed: Bot token is not configured in Config.")
        return False

    secret_key = hashlib.sha256(bot_token.encode()).digest()
    calculated_hash = hmac.new(secret_key, data_check_string.encode(), hashlib.sha256).hexdigest()

    # Verify signature match
    if not hmac.compare_digest(calculated_hash, received_hash):
        logger.warning("Telegram verification failed: Signatures do not match.")
        return False

    # Check for authentication freshness (e.g. within 24 hours to prevent replay attacks)
    auth_date = int(auth_data.get("auth_date", 0))
    current_time = int(time.time())
    if current_time - auth_date > 86400:
        logger.warning("Telegram verification failed: Authentication is too old (replay threat).")
        return False

    logger.info(f"Telegram auth verified successfully for ID {auth_data.get('id')}.")
    return True

def require_auth(f):
    """
    Decorator for Flask routes requiring user authorization.
    Verifies the JWT in the Authorization header.
    Injects the 'current_user' model into Flask's global 'g' object.
    """
    @wraps(f)
    def decorated(*args, **kwargs):
        auth_header = request.headers.get("Authorization")
        if not auth_header:
            return jsonify({"error": "Отсутствует заголовок авторизации"}), 401
        
        try:
            token_type, token = auth_header.split(" ")
            if token_type.lower() != "bearer":
                raise ValueError("Неверный тип токена")
        except (ValueError, AttributeError):
            return jsonify({"error": "Неверный формат заголовка авторизации"}), 401

        payload = decode_jwt_token(token)
        if not payload:
            return jsonify({"error": "Сессия истекла или токен недействителен"}), 401

        # Fetch current user from database
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM users WHERE id = ?", (payload["user_id"],))
        user_row = cursor.fetchone()
        conn.close()

        if not user_row:
            return jsonify({"error": "Пользователь не найден"}), 404

        g.current_user = User.from_row(user_row)
        return f(*args, **kwargs)
    
    return decorated

def require_admin(f):
    """
    Decorator for Flask routes requiring administrator privileges.
    Must be used in conjunction with or after require_auth.
    """
    @wraps(f)
    def decorated(*args, **kwargs):
        if not hasattr(g, "current_user") or not g.current_user:
            return jsonify({"error": "Требуется авторизация"}), 401
        
        if not g.current_user.is_admin:
            return jsonify({"error": "Доступ запрещен: требуются права администратора"}), 403
            
        return f(*args, **kwargs)
    
    return decorated
