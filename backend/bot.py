import telebot
from telebot import types
import json
import threading
import logging
from typing import Optional, List
from backend.config import Config
from backend.database import get_db_connection
from backend.models import User
from backend.validators import validate_group
from backend.notifier import queue_high_matches_notification

logger = logging.getLogger("stankinhub.bot")

# Global registration state storage
# Structure: {chat_id: {step: str, first_name: str, group: str, skills: list, goals: list, bio: str}}
user_registration_state = {}

bot = None
if Config.TELEGRAM_BOT_TOKEN:
    try:
        bot = telebot.TeleBot(Config.TELEGRAM_BOT_TOKEN, parse_mode="HTML")
        logger.info("pyTelegramBotAPI initialized successfully.")
    except Exception as e:
        logger.error(f"Failed to initialize telebot: {str(e)}")

# Standard lists for button selectors
AVAILABLE_SKILLS = ["Python", "JavaScript", "C++", "SolidWorks", "КОМПАС-3D", "Figma", "UI/UX", "SCADA", "Маркетинг", "Excel"]
AVAILABLE_GOALS = ["Найти команду 🤝", "Сделать стартап 🚀", "Научная работа 📚", "Обмен опытом 💬", "Найти ментора 🎓"]

def get_skills_keyboard(selected_skills: list) -> types.InlineKeyboardMarkup:
    """Generates inline keyboard for skills multi-select."""
    markup = types.InlineKeyboardMarkup(row_width=2)
    buttons = []
    for skill in AVAILABLE_SKILLS:
        is_selected = skill in selected_skills
        prefix = "✅ " if is_selected else ""
        buttons.append(types.InlineKeyboardButton(
            text=f"{prefix}{skill}",
            callback_data=f"skill_toggle:{skill}"
        ))
    markup.add(*buttons)
    markup.add(types.InlineKeyboardButton(text="Готово ➡️", callback_data="skill_done"))
    return markup

def get_goals_keyboard(selected_goals: list) -> types.InlineKeyboardMarkup:
    """Generates inline keyboard for goals multi-select."""
    markup = types.InlineKeyboardMarkup(row_width=1)
    buttons = []
    for goal in AVAILABLE_GOALS:
        is_selected = goal in selected_goals
        prefix = "✅ " if is_selected else ""
        buttons.append(types.InlineKeyboardButton(
            text=f"{prefix}{goal}",
            callback_data=f"goal_toggle:{goal}"
        ))
    markup.add(*buttons)
    markup.add(types.InlineKeyboardButton(text="Готово ➡️", callback_data="goal_done"))
    return markup

# --- Handlers ---
if bot:
    @bot.message_handler(commands=["start"])
    def cmd_start(message):
        chat_id = message.chat.id
        logger.info(f"Received /start from Telegram ID {chat_id}")

        # Check if user already exists in DB
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM users WHERE telegram_id = ?", (chat_id,))
        user_row = cursor.fetchone()
        conn.close()

        if user_row:
            user = User.from_row(user_row)
            bot.send_message(
                chat_id,
                f"👋 Привет, <b>{user.first_name}</b>!\n\n"
                f"Рады видеть тебя снова на платформе <b>StankinHub</b>. Твой профиль уже активен!\n\n"
                f"Нажми /profile чтобы посмотреть свои данные или /matches для подбора людей! 🚀"
            )
            return

        # Start multistep registration
        user_registration_state[chat_id] = {
            "step": "first_name",
            "skills": [],
            "goals": []
        }
        
        bot.send_message(
            chat_id,
            "🎓 <b>Добро пожаловать в StankinHub!</b>\n\n"
            "Это профессиональное сообщество для студентов МГТУ Станкин. Мы помогаем находить команды для хакатонов, "
            "соавторов для дипломов, научных работ и стартап-партнеров с помощью AI-алгоритмов.\n\n"
            "Давай создадим твой профиль за несколько шагов.\n\n"
            "📝 <b>Шаг 1 из 5: Как тебя зовут?</b> (Введи имя)"
        )

    @bot.message_handler(commands=["help"])
    def cmd_help(message):
        bot.send_message(
            message.chat.id,
            "💡 <b>Команды бота StankinHub:</b>\n\n"
            "/start — Регистрация и приветствие\n"
            "/profile — Посмотреть и изменить профиль\n"
            "/matches — Твои AI-матчи (рекомендации людей)\n"
            "/help — Список доступных команд"
        )

    @bot.message_handler(commands=["profile"])
    def cmd_profile(message):
        chat_id = message.chat.id
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM users WHERE telegram_id = ?", (chat_id,))
        user_row = cursor.fetchone()
        conn.close()

        if not user_row:
            bot.send_message(chat_id, "❌ Ты ещё не зарегистрирован. Напиши /start для регистрации.")
            return

        user = User.from_row(user_row)
        
        # Color coding for Stankin Directions
        direction_emoji = {"И": "🔵", "М": "🔴", "А": "🟡", "К": "🟣", "Э": "🟢"}.get(user.group_prefix[0], "⚪")

        profile_text = (
            f"👤 <b>Твой профиль StankinHub:</b>\n\n"
            f"<b>Имя:</b> {user.first_name} {user.last_name or ''}\n"
            f"{direction_emoji} <b>Группа:</b> <code>{user.group_prefix}</code>\n"
            f"💻 <b>Навыки:</b> {', '.join(user.skills)}\n"
            f"🎯 <b>Цели:</b> {', '.join(user.goals)}\n"
            f"💬 <b>О себе:</b> <i>{user.bio or 'Не заполнено'}</i>\n\n"
            f"🔗 <b>Сайт платформы:</b> http://localhost/profile"
        )
        bot.send_message(chat_id, profile_text)

    @bot.message_handler(commands=["matches"])
    def cmd_matches(message):
        chat_id = message.chat.id
        
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM users WHERE telegram_id = ?", (chat_id,))
        user_row = cursor.fetchone()
        conn.close()

        if not user_row:
            bot.send_message(chat_id, "❌ Ты еще не зарегистрирован. Напиши /start для начала.")
            return
            
        user = User.from_row(user_row)
        
        bot.send_message(chat_id, "🔄 <i>ИИ подбирает для тебя лучших студентов МГТУ Станкин... Пожалуйста, подожди.</i>")
        
        # Calculate/get matches using AI matcher
        from backend.ai_matcher import AIMatcher
        try:
            matches = AIMatcher.get_matches_for_user(user.id)
            if not matches:
                bot.send_message(chat_id, "😔 Мы пока не нашли подходящих людей. Попробуй позже, когда зарегистрируется больше студентов!")
                return

            # Display first match card
            send_match_card(chat_id, matches, 0)
        except Exception as e:
            logger.error(f"Failed to generate matches in Telegram command: {str(e)}", exc_info=True)
            bot.send_message(chat_id, "⚠️ Ошибка ИИ-матчинга. Попробуй снова чуть позже.")

    # --- Match navigation via callbacks ---
    @bot.callback_query_handler(func=lambda call: call.data.startswith("match_nav:"))
    def handle_match_navigation(call):
        chat_id = call.message.chat.id
        _, index_str = call.data.split(":")
        index = int(index_str)

        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT id FROM users WHERE telegram_id = ?", (chat_id,))
        user_row = cursor.fetchone()
        conn.close()

        if not user_row:
            bot.answer_callback_query(call.id, "Зарегистрируйтесь сначала!")
            return

        user_id = user_row["id"]
        from backend.ai_matcher import AIMatcher
        matches = AIMatcher.get_matches_for_user(user_id)

        if not matches or index < 0 or index >= len(matches):
            bot.answer_callback_query(call.id, "Конец списка.")
            return

        bot.answer_callback_query(call.id)
        # Edit the card content with new index match
        send_match_card(chat_id, matches, index, message_id=call.message.message_id)

    def send_match_card(chat_id: int, matches: list, index: int, message_id: Optional[int] = None):
        """Sends or updates a specific match recommendation card."""
        match = matches[index]
        score = match["score"]
        explanation = match["explanation"]
        mu = match["user"]

        emoji = {"И": "🔵", "М": "🔴", "А": "🟡", "К": "🟣", "Э": "🟢"}.get(mu["group_prefix"][0], "⚪")
        
        card_text = (
            f"🔥 <b>Идеальное совпадение ({score}%)!</b> ({index + 1} из {len(matches)})\n\n"
            f"👤 <b>{mu['first_name']} {mu['last_name'] or ''}</b>\n"
            f"{emoji} <b>Группа:</b> <code>{mu['group_prefix']}</code>\n"
            f"💻 <b>Навыки:</b> {', '.join(mu['skills'])}\n"
            f"🎯 <b>Цели:</b> {', '.join(mu['goals'])}\n\n"
            f"💬 <b>О себе:</b> <i>«{mu['bio'] or 'Не указано'}»</i>\n\n"
            f"✨ <b>ИИ Анализ:</b>\n"
            f"<i>{explanation}</i>\n\n"
            f"Связаться: @{mu['username'] or ''}"
        )

        markup = types.InlineKeyboardMarkup(row_width=2)
        
        # Navigation buttons
        nav_buttons = []
        if index > 0:
            nav_buttons.append(types.InlineKeyboardButton(text="⬅️ Предыдущий", callback_data=f"match_nav:{index - 1}"))
        if index < len(matches) - 1:
            nav_buttons.append(types.InlineKeyboardButton(text="Следующий ➡️", callback_data=f"match_nav:{index + 1}"))
            
        markup.add(*nav_buttons)

        # Contact and save buttons
        markup.add(
            types.InlineKeyboardButton(text="💬 Написать в Telegram", url=f"https://t.me/{mu['username'] or ''}"),
        )

        if message_id:
            bot.edit_message_text(card_text, chat_id, message_id, reply_markup=markup)
        else:
            bot.send_message(chat_id, card_text, reply_markup=markup)

    # --- Registration Multi-select callback handlers ---
    @bot.callback_query_handler(func=lambda call: call.data.startswith("skill_toggle:") or call.data == "skill_done")
    def handle_skill_selection(call):
        chat_id = call.message.chat.id
        state = user_registration_state.get(chat_id)
        
        if not state or state["step"] != "skills":
            bot.answer_callback_query(call.id, "Сессия устарела или неактивна.")
            return

        if call.data == "skill_done":
            if not state["skills"]:
                bot.answer_callback_query(call.id, "Выбери хотя бы один навык!", show_alert=True)
                return
            
            # Transition to goals
            state["step"] = "goals"
            bot.answer_callback_query(call.id)
            bot.edit_message_text(
                "🎯 <b>Шаг 4 из 5: Какие твои главные цели на платформе?</b>\n\n"
                "Выбери несколько целей ниже кнопками, а затем нажми 'Готово'.",
                chat_id,
                call.message.message_id,
                reply_markup=get_goals_keyboard([])
            )
            return

        # Handle skill toggles
        skill = call.data.split(":")[1]
        if skill in state["skills"]:
            state["skills"].remove(skill)
        else:
            state["skills"].append(skill)
            
        bot.answer_callback_query(call.id, f"Выбран: {skill}")
        # Refresh the inline keyboard to show checked marks
        bot.edit_message_reply_markup(chat_id, call.message.message_id, reply_markup=get_skills_keyboard(state["skills"]))

    @bot.callback_query_handler(func=lambda call: call.data.startswith("goal_toggle:") or call.data == "goal_done")
    def handle_goal_selection(call):
        chat_id = call.message.chat.id
        state = user_registration_state.get(chat_id)
        
        if not state or state["step"] != "goals":
            bot.answer_callback_query(call.id, "Сессия устарела или неактивна.")
            return

        if call.data == "goal_done":
            if not state["goals"]:
                bot.answer_callback_query(call.id, "Выбери хотя бы одну цель!", show_alert=True)
                return
            
            # Transition to Bio
            state["step"] = "bio"
            bot.answer_callback_query(call.id)
            bot.edit_message_text(
                "💬 <b>Шаг 5 из 5: Расскажи немного о себе (Био)</b>\n\n"
                "Например: 'Учусь на 2 курсе, интересуюсь робототехникой, ищу соавтора для научной статьи про робоманипуляторы.'\n"
                "Напиши это текстовым сообщением в чат.",
                chat_id,
                call.message.message_id
            )
            return

        # Handle goal toggles
        goal = call.data.split(":")[1]
        if goal in state["goals"]:
            state["goals"].remove(goal)
        else:
            state["goals"].append(goal)
            
        bot.answer_callback_query(call.id, f"Выбрано: {goal}")
        bot.edit_message_reply_markup(chat_id, call.message.message_id, reply_markup=get_goals_keyboard(state["goals"]))

    # --- Text Handlers for registration wizard ---
    @bot.message_handler(func=lambda msg: msg.chat.id in user_registration_state)
    def handle_registration_text(message):
        chat_id = message.chat.id
        state = user_registration_state[chat_id]
        step = state["step"]

        if step == "first_name":
            name = message.text.strip()
            if len(name) < 2:
                bot.send_message(chat_id, "❌ Имя слишком короткое. Введи реальное имя:")
                return
            
            state["first_name"] = name
            state["step"] = "group"
            bot.send_message(
                chat_id,
                f"Приятно познакомиться, {name}!\n\n"
                f"🏫 <b>Шаг 2 из 5: Из какой ты группы?</b>\n"
                f"Введи полное название в формате <b>ХДБ-ГГ-НН</b> (например: <code>ИДБ-23-07</code>, <code>МДБ-22-03</code>)."
            )

        elif step == "group":
            group_input = message.text.strip()
            is_valid, sanitized_group = validate_group(group_input)
            
            if not is_valid:
                bot.send_message(
                    chat_id,
                    "❌ Неверный формат группы!\n"
                    "Группа должна начинаться с буквы направления (И, М, А, К, Э), содержать ДБ (или аналог), год и номер группы. "
                    "Пример: <code>ИДБ-23-07</code>. Попробуй ввести еще раз:"
                )
                return

            state["group"] = sanitized_group
            state["step"] = "skills"
            
            # Provide standard skills picker
            bot.send_message(
                chat_id,
                f"Отлично! Группа {sanitized_group} принята.\n\n"
                f"💻 <b>Шаг 3 из 5: Какими навыками ты обладаешь?</b>\n"
                f"Выбери навыки из списка ниже, нажимая кнопки (можно выбрать несколько). По окончании нажми 'Готово'.",
                reply_markup=get_skills_keyboard([])
            )

        elif step == "bio":
            bio_text = message.text.strip()
            if len(bio_text) < 10:
                bot.send_message(chat_id, "❌ Расскажи о себе немного подробнее (хотя бы 10 символов):")
                return
            
            state["bio"] = bio_text
            
            # Complete registration
            try:
                conn = get_db_connection()
                cursor = conn.cursor()
                
                # Check if username exists
                username = message.from_user.username
                last_name = message.from_user.last_name
                
                cursor.execute("""
                    INSERT INTO users (telegram_id, username, first_name, last_name, group_prefix, skills, goals, bio, telegram_photo_url, is_admin)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, '', 0)
                """, (
                    chat_id,
                    username,
                    state["first_name"],
                    last_name,
                    state["group"],
                    json.dumps(state["skills"]),
                    json.dumps(state["goals"]),
                    state["bio"]
                ))
                
                new_id = cursor.lastrowid
                conn.commit()
                conn.close()

                bot.send_message(
                    chat_id,
                    "🎉 <b>Регистрация в StankinHub успешно завершена!</b>\n\n"
                    "Твой профиль сохранен и теперь виден другим студентам.\n"
                    "Наш ИИ-помощник уже анализирует базу, чтобы подобрать для тебя идеальные совпадения.\n\n"
                    "Набери /matches чтобы просмотреть рекомендации, или зайди на сайт http://localhost/ для детального поиска! 🚀"
                )
                
                # Cleanup state
                del user_registration_state[chat_id]
                
                # Dispatch background match notifier to calculate matches and send alerts
                queue_high_matches_notification(new_id)

            except Exception as e:
                logger.error(f"Failed to register user {chat_id} in bot: {str(e)}", exc_info=True)
                bot.send_message(chat_id, "⚠️ Произошла внутренняя ошибка при сохранении профиля. Пожалуйста, напиши /start для повторной попытки.")
                del user_registration_state[chat_id]

    def start_bot_polling():
        """Starts the bot polling inside a non-blocking daemon thread."""
        def run():
            logger.info("Starting Telegram Bot long-polling...")
            try:
                bot.infinity_polling(timeout=20, long_polling_timeout=10)
            except Exception as e:
                logger.critical(f"Bot infinity polling crashed: {str(e)}", exc_info=True)
                
        t = threading.Thread(target=run, daemon=True)
        t.start()
        logger.info("Bot polling thread started successfully.")
else:
    def start_bot_polling():
        logger.warning("Bot polling skipped: BOT_TOKEN is empty.")
