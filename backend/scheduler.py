import time
import logging
import threading
from datetime import datetime, timedelta
from backend.database import get_db_connection
from backend.notifier import send_telegram_message, add_in_app_notification

logger = logging.getLogger("stankinhub.scheduler")

class DailyDigestScheduler:
    def __init__(self):
        self.running = False
        self.thread = None

    def start(self):
        """Starts the background scheduler thread."""
        if self.running:
            logger.warning("Scheduler is already running.")
            return

        self.running = True
        self.thread = threading.Thread(target=self._scheduler_loop, daemon=True)
        self.thread.start()
        logger.info("Daily digest scheduler started in the background.")

    def stop(self):
        """Stops the scheduler thread safely."""
        self.running = False
        logger.info("Daily digest scheduler stopping...")

    def _scheduler_loop(self):
        """
        Main loop checking the current time every 60 seconds.
        Triggers the digest generation once a day at exactly 10:00 AM.
        Using a standard background thread eliminates heavy dependencies like APScheduler
        while maintaining perfect reliability in low-resource environments (Docker/VM).
        """
        logger.info("Scheduler background loop entered.")
        last_run_date = None

        while self.running:
            now = datetime.now()
            
            # Check if it is 10:00 AM and we haven't run today
            if now.hour == 10 and now.minute == 0 and last_run_date != now.date():
                logger.info("Daily digest time reached (10:00 AM). Processing digests...")
                try:
                    self._generate_and_send_digests()
                    last_run_date = now.date()
                    logger.info("Daily digest processing completed successfully.")
                except Exception as e:
                    logger.error(f"Error executing daily digest task: {str(e)}", exc_info=True)
            
            # Sleep for 30 seconds to avoid missing the minute slot and minimize CPU usage
            time.sleep(30)

    def _generate_and_send_digests(self):
        """
        Gathers stats and matches from the database and sends daily updates to users.
        """
        conn = get_db_connection()
        cursor = conn.cursor()
        
        # Get count of total users
        cursor.execute("SELECT COUNT(*) as count FROM users")
        total_users = cursor.fetchone()["count"]
        
        # Get users registered in last 24 hours
        yesterday = (datetime.now() - timedelta(days=1)).strftime("%Y-%m-%d %H:%M:%S")
        cursor.execute("SELECT COUNT(*) as count FROM users WHERE created_at >= ?", (yesterday,))
        new_users_24h = cursor.fetchone()["count"]
        
        # Fetch all active users to send custom alerts
        cursor.execute("SELECT id, telegram_id, first_name FROM users")
        users = cursor.fetchall()
        conn.close()

        logger.info(f"Generating digests. Total users: {total_users}. New in 24h: {new_users_24h}.")

        for user in users:
            user_id = user["id"]
            tg_id = user["telegram_id"]
            first_name = user["first_name"]

            # If there are new users, let them know there could be new potential matches!
            if new_users_24h > 0:
                digest_text = (
                    f"☀️ <b>Доброе утро, {first_name}! Это твой утренний дайджест StankinHub!</b>\n\n"
                    f"📊 <b>За последние 24 часа:</b>\n"
                    f"• На платформе зарегистрировалось <b>{new_users_24h}</b> новых студентов!\n"
                    f"• Всего участников в сообществе Станкина: <b>{total_users}</b>!\n\n"
                    f"Зайди на сайт StankinHub, чтобы проверить обновленные совпадения и найти соавторов для проектов, "
                    f"напарников на хакатоны или просто классных друзей из МГТУ Станкин! 🚀\n\n"
                    f"🔗 Переходи в профиль: <a href='http://localhost/profile'>StankinHub</a>"
                )
                
                # Send telegram message
                send_telegram_message(tg_id, digest_text)
                
                # Add in-app notification
                add_in_app_notification(
                    user_id=user_id,
                    title="Утренний дайджест",
                    message=f"На платформе появились новые студенты ({new_users_24h} за сутки). Проверьте свои совпадения!"
                )
            else:
                # Standard greeting if no new users, just to keep the engagement
                digest_text = (
                    f"☀️ <b>Доброе утро, {first_name}!</b>\n\n"
                    f"Сегодня в StankinHub всё спокойно. В сообществе уже <b>{total_users}</b> студентов!\n"
                    f"Самое время обновить свои навыки или просмотреть список сохранённых контактов, чтобы написать им в Telegram!\n\n"
                    f"Хорошего учебного дня в МГТУ Станкин! 🎓"
                )
                # Send telegram message occasionally or keep it silent? Let's send a friendly digest.
                send_telegram_message(tg_id, digest_text)

# Singleton scheduler
scheduler = DailyDigestScheduler()
