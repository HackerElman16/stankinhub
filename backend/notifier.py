import telebot
import logging
import threading
import json
from typing import Optional, List, Any
from backend.config import Config
from backend.database import get_db_connection
from backend.models import User

logger = logging.getLogger("stankinhub.notifier")

# Initialize the telebot inside a helper function or as a module property, safely
bot_instance = None
if Config.TELEGRAM_BOT_TOKEN:
    try:
        bot_instance = telebot.TeleBot(Config.TELEGRAM_BOT_TOKEN, parse_mode="HTML")
        logger.info("Telegram Bot API initialized successfully for notifications.")
    except Exception as e:
        logger.error(f"Failed to initialize TeleBot client: {str(e)}")

def send_telegram_message(telegram_id: int, text: str, reply_markup: Optional[Any] = None) -> bool:
    """
    Sends a telegram message to a user safely.
    Catches any API errors (e.g. user blocked bot) and logs them without crashing.
    """
    if not bot_instance:
        logger.warning(f"Skipping sending message to {telegram_id} - Bot is not initialized.")
        return False
    
    try:
        bot_instance.send_message(telegram_id, text, reply_markup=reply_markup)
        logger.info(f"Notification successfully sent to Telegram ID {telegram_id}.")
        return True
    except Exception as e:
        logger.error(f"Failed to send Telegram message to {telegram_id}: {str(e)}")
        return False

def add_in_app_notification(user_id: int, title: str, message: str):
    """Saves a notification to the database for the user's in-app notification center."""
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("""
            INSERT INTO notifications (user_id, title, message, is_read)
            VALUES (?, ?, ?, 0)
        """, (user_id, title, message))
        conn.commit()
        logger.info(f"Saved in-app notification for User ID {user_id}: '{title}'")
    except Exception as e:
        logger.error(f"Failed to save in-app notification: {str(e)}")
    finally:
        conn.close()

def notify_high_matches_background(new_user_id: int):
    """
    Runs in a background thread.
    Calculates matches for the new user, and sends notifications to both the new user
    and existing users if they have a match score >= 75%.
    """
    # Import inside function to avoid circular dependencies
    from backend.ai_matcher import AIMatcher

    logger.info(f"Background match calculation started for new user ID {new_user_id}...")
    
    # 1. Fetch new user info
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM users WHERE id = ?", (new_user_id,))
    new_user_row = cursor.fetchone()
    conn.close()
    
    if not new_user_row:
        logger.error(f"Background notifier: User ID {new_user_id} not found in DB.")
        return
        
    new_user = User.from_row(new_user_row)
    
    try:
        # Calculate matches for the new user
        matches = AIMatcher.get_matches_for_user(new_user_id)
        
        # 2. Iterate through matches
        for m in matches:
            match_score = m["score"]
            match_user = m["user"]  # Dictionary representing the other user
            match_user_id = match_user["id"]
            match_tg_id = match_user["telegram_id"]
            
            # If match is high (>= 75%)
            if match_score >= 75:
                # Notify existing user about the new student
                tg_text = (
                    f"⚡️ <b>Новое крутое совпадение в StankinHub!</b>\n\n"
                    f"На платформе зарегистрировался новый студент с высоким совпадением (<b>{match_score}%</b>)!\n\n"
                    f"👤 <b>{new_user.first_name} {new_user.last_name or ''}</b> (группа <code>{new_user.group_prefix}</code>)\n"
                    f"💡 <b>Навыки:</b> {', '.join(new_user.skills)}\n"
                    f"🎯 <b>Цели:</b> {', '.join(new_user.goals)}\n\n"
                    f"💬 <i>«{new_user.bio or ''}»</i>\n\n"
                    f"ИИ объясняет подбор:\n"
                    f"✨ <i>{m['explanation']}</i>\n\n"
                    f"Связаться с ним: @{new_user.username or ''}"
                )
                
                # Send TG notification
                send_telegram_message(match_tg_id, tg_text)
                
                # Add in-app notification
                add_in_app_notification(
                    user_id=match_user_id,
                    title="Новое высокое совпадение!",
                    message=f"У вас {match_score}% совпадения со студентом {new_user.first_name} из группы {new_user.group_prefix}."
                )

        logger.info(f"Background match notifications complete for user ID {new_user_id}.")
        
    except Exception as e:
        logger.error(f"Error in background matching/notification thread: {str(e)}", exc_info=True)

def queue_high_matches_notification(new_user_id: int):
    """Spawns a background thread to process match notifications without blocking the API response."""
    thread = threading.Thread(target=notify_high_matches_background, args=(new_user_id,), daemon=True)
    thread.start()
    logger.info(f"Spawned match calculation thread for user ID {new_user_id}.")

def send_system_broadcast(title: str, text: str):
    """Broadcasts a system-wide Telegram message to all registered users."""
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT id, telegram_id, first_name FROM users")
    users = cursor.fetchall()
    conn.close()

    logger.info(f"Starting system broadcast to {len(users)} users: '{title}'...")
    
    success_count = 0
    for u in users:
        formatted_message = (
            f"📢 <b>{title}</b>\n\n"
            f"Привет, {u['first_name']}!\n\n"
            f"{text}"
        )
        if send_telegram_message(u["telegram_id"], formatted_message):
            success_count += 1
            
        # Also log in-app notification
        add_in_app_notification(u["id"], title, text)
        
    logger.info(f"Broadcast completed. Successfully sent to {success_count}/{len(users)} users.")
