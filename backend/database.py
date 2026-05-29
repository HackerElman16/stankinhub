import sqlite3
import os
import json
import logging
from datetime import datetime
from backend.config import Config

logger = logging.getLogger("stankinhub.database")

def get_db_connection():
    """Establishes and returns an active SQLite database connection."""
    # Ensure parent directory exists to avoid OperationalError in clean cloud mounts
    db_dir = os.path.dirname(Config.DB_PATH)
    if db_dir and not os.path.exists(db_dir):
        os.makedirs(db_dir, exist_ok=True)
        logger.info(f"Created database directory: {db_dir}")

    conn = sqlite3.connect(Config.DB_PATH)
    conn.row_factory = sqlite3.Row
    # Enable foreign keys support
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn

def init_db():
    """Initializes the database schema and indices."""
    conn = get_db_connection()
    cursor = conn.cursor()

    logger.info("Initializing database tables...")

    # 1. Users Table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            telegram_id INTEGER UNIQUE NOT NULL,
            username TEXT,
            first_name TEXT NOT NULL,
            last_name TEXT,
            group_prefix TEXT NOT NULL, -- Format: ХДБ-ГГ-НН
            skills TEXT NOT NULL,       -- JSON array of strings
            goals TEXT NOT NULL,        -- JSON array of strings or plain text
            bio TEXT,
            telegram_photo_url TEXT,
            is_admin INTEGER DEFAULT 0,  -- 1 for admin, 0 for user
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
    """)

    # 2. Matches Cache Table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS matches_cache (
            user_id_1 INTEGER,
            user_id_2 INTEGER,
            score INTEGER NOT NULL,
            explanation TEXT NOT NULL,
            calculated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            PRIMARY KEY (user_id_1, user_id_2),
            FOREIGN KEY (user_id_1) REFERENCES users(id) ON DELETE CASCADE,
            FOREIGN KEY (user_id_2) REFERENCES users(id) ON DELETE CASCADE
        );
    """)

    # 3. Saved Matches Table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS saved_matches (
            user_id INTEGER,
            match_id INTEGER,
            saved_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            PRIMARY KEY (user_id, match_id),
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
            FOREIGN KEY (match_id) REFERENCES users(id) ON DELETE CASCADE
        );
    """)

    # 4. Notifications Table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS notifications (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            title TEXT NOT NULL,
            message TEXT NOT NULL,
            is_read INTEGER DEFAULT 0, -- 0 for unread, 1 for read
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
        );
    """)

    # 5. Reports Table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS reports (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            reporter_id INTEGER NOT NULL,
            reported_id INTEGER NOT NULL,
            reason TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (reporter_id) REFERENCES users(id) ON DELETE CASCADE,
            FOREIGN KEY (reported_id) REFERENCES users(id) ON DELETE CASCADE
        );
    """)

    # 6. Events Table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS events (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            event_type TEXT NOT NULL,
            payload TEXT NOT NULL, -- JSON string
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
    """)

    # Indexes (Requirement: telegram_id, group_prefix, created_at)
    logger.info("Creating database indices...")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_users_telegram_id ON users(telegram_id);")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_users_group_prefix ON users(group_prefix);")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_users_created_at ON users(created_at);")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_matches_cache_u1 ON matches_cache(user_id_1);")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_matches_cache_u2 ON matches_cache(user_id_2);")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_notifications_user ON notifications(user_id);")

    conn.commit()
    conn.close()
    logger.info("Database initialized successfully.")

def seed_db():
    """Seeds the database with 20 realistic Stankin student profiles."""
    conn = get_db_connection()
    cursor = conn.cursor()

    # Check if database is already seeded
    cursor.execute("SELECT COUNT(*) as count FROM users")
    if cursor.fetchone()["count"] > 0:
        logger.info("Database already seeded. Skipping seed process.")
        conn.close()
        return

    logger.info("Seeding database with 20 Stankin students...")

    students = [
        # ИДБ (Информационные технологии - Синий)
        {
            "telegram_id": 100001,
            "username": "alex_tech",
            "first_name": "Алексей",
            "last_name": "Иванов",
            "group_prefix": "ИДБ-23-07",
            "skills": json.dumps(["Python", "SQL", "Flask", "Docker", "Git"]),
            "goals": json.dumps(["Найти backend-разработчика в команду", "Сделать стартап", "Освоить Ollama"]),
            "bio": "Учусь на ИТ. Люблю писать бэкенд на Python. Хочу создать крутой сервис для станкиновцев.",
            "telegram_photo_url": "",
            "is_admin": 1
        },
        {
            "telegram_id": 100002,
            "username": "daria_code",
            "first_name": "Дарья",
            "last_name": "Смирнова",
            "group_prefix": "ИДБ-22-01",
            "skills": json.dumps(["JavaScript", "HTML", "CSS", "UI/UX Design", "Figma"]),
            "goals": json.dumps(["Найти крутого питониста для дипломного проекта", "Поработать над дизайном"]),
            "bio": "Фронтендер и дизайнер. Станкин — сила. Хочу навести красоту в студенческих интерфейсах.",
            "telegram_photo_url": "",
            "is_admin": 0
        },
        {
            "telegram_id": 100003,
            "username": "mikhail_ai",
            "first_name": "Михаил",
            "last_name": "Кузнецов",
            "group_prefix": "ИДБ-23-07",
            "skills": json.dumps(["Python", "PyTorch", "Data Science", "Machine Learning"]),
            "goals": json.dumps(["Исследовать возможности Ollama", "Обменяться опытом в ML"]),
            "bio": "Изучаю нейронки, обожаю Llama и HuggingFace. Ищу единомышленников.",
            "telegram_photo_url": "",
            "is_admin": 0
        },
        {
            "telegram_id": 100004,
            "username": "ekaterina_dev",
            "first_name": "Екатерина",
            "last_name": "Попова",
            "group_prefix": "ИДБ-24-03",
            "skills": json.dumps(["C++", "Qt", "Алгоритмы", "ООП"]),
            "goals": json.dumps(["Понять, как устроен бэкенд сайтов", "Найти ментора"]),
            "bio": "Первокурсница. Учу C++ на кафедре, но хочу развиваться в веб-технологиях.",
            "telegram_photo_url": "",
            "is_admin": 0
        },
        # МДБ (Машиностроительные технологии - Красный)
        {
            "telegram_id": 100005,
            "username": "sergey_cad",
            "first_name": "Сергей",
            "last_name": "Васильев",
            "group_prefix": "МДБ-22-03",
            "skills": json.dumps(["COMPAS-3D", "SolidWorks", "CNC Programming", "Материаловедение"]),
            "goals": json.dumps(["Найти программиста для создания плагина к КОМПАС-3D", "Обсудить 3D печать"]),
            "bio": "Будущий инженер-конструктор. Моделирую всё, что движется и не движется.",
            "telegram_photo_url": "",
            "is_admin": 0
        },
        {
            "telegram_id": 100006,
            "username": "elena_mech",
            "first_name": "Елена",
            "last_name": "Соколова",
            "group_prefix": "МДБ-23-01",
            "skills": json.dumps(["SolidWorks", "AutoCAD", "Технический английский", "3D Printing"]),
            "goals": json.dumps(["Найти соавтора для научной статьи", "Обменяться опытом проектирования"]),
            "bio": "Интересуюсь аддитивными технологиями и робототехникой. Пишу статьи.",
            "telegram_photo_url": "",
            "is_admin": 0
        },
        {
            "telegram_id": 100007,
            "username": "dmitry_cnc",
            "first_name": "Дмитрий",
            "last_name": "Михайлов",
            "group_prefix": "МДБ-21-02",
            "skills": json.dumps(["CNC Programming", "CAM системы", "Чертежи", "Управление проектами"]),
            "goals": json.dumps(["Поделиться опытом работы на производстве", "Найти стажировку"]),
            "bio": "4 курс. Работаю оператором ЧПУ на полставки. Знаю как превратить код в металл.",
            "telegram_photo_url": "",
            "is_admin": 0
        },
        # АДБ (Автоматизация - Голубой)
        {
            "telegram_id": 100008,
            "username": "artyom_plc",
            "first_name": "Артём",
            "last_name": "Новиков",
            "group_prefix": "АДБ-24-01",
            "skills": json.dumps(["Arduino", "STM32", "C++", "ПЛК", "Пайка"]),
            "goals": json.dumps(["Собрать робота на хакатон", "Найти программиста интерфейсов"]),
            "bio": "Эмбеддер до мозга костей. Железо — моя страсть. Ищу тех, кто напишет красивый софт под мои девайсы.",
            "telegram_photo_url": "",
            "is_admin": 0
        },
        {
            "telegram_id": 100009,
            "username": "maria_rob",
            "first_name": "Мария",
            "last_name": "Федорова",
            "group_prefix": "АДБ-23-02",
            "skills": json.dumps(["ROS", "Python", "C++", "Линейная алгебра"]),
            "goals": json.dumps(["Найти команду на хакатон по робототехнике", "Выучить алгоритмы SLAM"]),
            "bio": "Пишу код для робоманипуляторов. Люблю робототехнику и математику.",
            "telegram_photo_url": "",
            "is_admin": 0
        },
        {
            "telegram_id": 100010,
            "username": "kirill_scada",
            "first_name": "Кирилл",
            "last_name": "Морозов",
            "group_prefix": "АДБ-22-04",
            "skills": json.dumps(["SCADA", "ПЛК", "Python", "Industrial Ethernet"]),
            "goals": json.dumps(["Найти сокомандников для промышленной автоматизации"]),
            "bio": "Интегрирую датчики и контроллеры. Знаю, как автоматизировать завод.",
            "telegram_photo_url": "",
            "is_admin": 0
        },
        # КДБ (Компьютерные системы - Фиолетовый)
        {
            "telegram_id": 100011,
            "username": "nikita_sys",
            "first_name": "Никита",
            "last_name": "Петров",
            "group_prefix": "КДБ-23-01",
            "skills": json.dumps(["Linux", "Bash", "Networks", "Docker", "Cybersecurity"]),
            "goals": json.dumps(["Найти разработчиков для настройки CI/CD", "Обсудить безопасность сетей"]),
            "bio": "Начинающий DevOps и системный администратор. Могу настроить сервак за 5 минут.",
            "telegram_photo_url": "",
            "is_admin": 0
        },
        {
            "telegram_id": 100012,
            "username": "anna_sec",
            "first_name": "Анна",
            "last_name": "Волкова",
            "group_prefix": "КДБ-22-02",
            "skills": json.dumps(["Python", "Cryptography", "Reverse Engineering", "Linux"]),
            "goals": json.dumps(["Найти команду для участия в CTF", "Повысить навыки в реверсе"]),
            "bio": "Увлекаюсь информационной безопасностью. Играю в CTF, ищу единомышленников из Станкина.",
            "telegram_photo_url": "",
            "is_admin": 0
        },
        {
            "telegram_id": 100013,
            "username": "vlad_hardware",
            "first_name": "Владислав",
            "last_name": "Соловьев",
            "group_prefix": "КДБ-24-02",
            "skills": json.dumps(["VHDL", "FPGA", "Схемотехника", "Assembler"]),
            "goals": json.dumps(["Понять практическое применение ПЛИС", "Найти старшекурсников"]),
            "bio": "Изучаю схемотехнику и FPGA. Люблю проектировать процессоры на логических вентилях.",
            "telegram_photo_url": "",
            "is_admin": 0
        },
        # ЭДБ (Экономика - Зелёный)
        {
            "telegram_id": 100014,
            "username": "olga_biz",
            "first_name": "Ольга",
            "last_name": "Васильева",
            "group_prefix": "ЭДБ-23-03",
            "skills": json.dumps(["Маркетинг", "Бизнес-планирование", "Презентации", "Excel"]),
            "goals": json.dumps(["Найти IT-разработчиков для запуска стартапа", "Упаковать проект для инвесторов"]),
            "bio": "Отвечаю за бизнес-часть в проектах. Знаю, как продать даже самую безумную идею.",
            "telegram_photo_url": "",
            "is_admin": 0
        },
        {
            "telegram_id": 100015,
            "username": "pavel_fin",
            "first_name": "Павел",
            "last_name": "Романов",
            "group_prefix": "ЭДБ-22-01",
            "skills": json.dumps(["Финансовый анализ", "SQL", "PowerBI", "Экономика"]),
            "goals": json.dumps(["Найти проекты для анализа данных", "Составить финансовую модель"]),
            "bio": "Экономист с уклоном в аналитику. Помогу рассчитать юнит-экономику вашего приложения.",
            "telegram_photo_url": "",
            "is_admin": 0
        },
        {
            "telegram_id": 100016,
            "username": "tatyana_pm",
            "first_name": "Татьяна",
            "last_name": "Захарова",
            "group_prefix": "ЭДБ-24-01",
            "skills": json.dumps(["Agile", "Scrum", "Trello", "Коммуникации", "Тайм-менеджмент"]),
            "goals": json.dumps(["Найти команду для практики Scrum-мастерства", "Управлять IT проектом"]),
            "bio": "Менеджер проектов. Наведу порядок в бэклоге, подружу дизайнеров с разработчиками.",
            "telegram_photo_url": "",
            "is_admin": 0
        },
        # Разношерстные студенты для разнообразия
        {
            "telegram_id": 100017,
            "username": "egor_fullstack",
            "first_name": "Егор",
            "last_name": "Николаев",
            "group_prefix": "ИДБ-22-05",
            "skills": json.dumps(["Python", "JavaScript", "React", "Node.js", "Docker"]),
            "goals": json.dumps(["Помочь новичкам с проектами", "Найти интересные задачи"]),
            "bio": "Фуллстек-разработчик. Пишу код днём и ночью. Готов вписаться в крутой проект.",
            "telegram_photo_url": "",
            "is_admin": 0
        },
        {
            "telegram_id": 100018,
            "username": "julia_design",
            "first_name": "Юлия",
            "last_name": "Степанова",
            "group_prefix": "ИДБ-23-08",
            "skills": json.dumps(["Figma", "Photoshop", "UI/UX Design", "Иллюстрация"]),
            "goals": json.dumps(["Нарисовать крутой дизайн", "Собрать портфолио"]),
            "bio": "Проектирую удобные и эстетичные интерфейсы. Мечтаю переделать сайт Станкина.",
            "telegram_photo_url": "",
            "is_admin": 0
        },
        {
            "telegram_id": 100019,
            "username": "maksim_laser",
            "first_name": "Максим",
            "last_name": "Козлов",
            "group_prefix": "МДБ-23-05",
            "skills": json.dumps(["Лазерные технологии", "AutoCAD", "Физика оптики"]),
            "goals": json.dumps(["Найти единомышленников для научной работы", "Обсудить лазеры"]),
            "bio": "Исследую лазерное спекание и обработку металлов. Оптика — моё всё.",
            "telegram_photo_url": "",
            "is_admin": 0
        },
        {
            "telegram_id": 100020,
            "username": "sasha_data",
            "first_name": "Александра",
            "last_name": "Лебедева",
            "group_prefix": "ИДБ-24-02",
            "skills": json.dumps(["Python", "Pandas", "Matplotlib", "SQL"]),
            "goals": json.dumps(["Научиться строить дашборды", "Найти ментора по бэкенду"]),
            "bio": "Студентка 1 курса. Обожаю возиться с таблицами и графиками. Хочу в Data Science.",
            "telegram_photo_url": "",
            "is_admin": 0
        }
    ]

    for student in students:
        cursor.execute("""
            INSERT INTO users (telegram_id, username, first_name, last_name, group_prefix, skills, goals, bio, telegram_photo_url, is_admin)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            student["telegram_id"],
            student["username"],
            student["first_name"],
            student["last_name"],
            student["group_prefix"],
            student["skills"],
            student["goals"],
            student["bio"],
            student["telegram_photo_url"],
            student["is_admin"]
        ))

    conn.commit()
    conn.close()
    logger.info("Database successfully seeded with 20 Stankin students.")

if __name__ == "__main__":
    init_db()
    seed_db()
