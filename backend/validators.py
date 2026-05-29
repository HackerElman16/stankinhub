import re
import logging
from typing import Tuple, Dict, Any, List, Optional

logger = logging.getLogger("stankinhub.validators")

# Stankin group regex: e.g. ИДБ-23-07, МДБ-22-03, АДБ-24-01
# [ИМАКЭ] - Letters for направления (И, М, А, К, Э)
# ДБ - Bachelor/Budget (could also support СБ for specialist, let's allow [ДСМ]Б to be flexible, but strict to user's ХДБ-ГГ-НН format where Х is the direction letter)
GROUP_REGEX = re.compile(r"^[ИМАКЭ]ДБ-\d{2}-\d{2}$", re.IGNORECASE)

VALID_DIRECTIONS = {
    "И": "Информационные технологии",
    "М": "Машиностроение",
    "А": "Автоматизация",
    "К": "Компьютерные системы",
    "Э": "Экономика"
}

def validate_group(group_str: str) -> Tuple[bool, str]:
    """
    Validates a Stankin group format.
    Must match the format: ХДБ-ГГ-НН (e.g. ИДБ-23-07)
    Returns (is_valid, sanitized_group_str)
    """
    if not group_str or not isinstance(group_str, str):
        return False, ""
    
    sanitized = group_str.strip().upper()
    if not GROUP_REGEX.match(sanitized):
        return False, ""
    
    return True, sanitized

def get_direction_from_group(group_str: str) -> str:
    """Extracts direction letter from a validated group string."""
    if not group_str or len(group_str) < 1:
        return ""
    first_char = group_str[0].upper()
    return VALID_DIRECTIONS.get(first_char, "Другое")

def validate_user_profile_data(data: Dict[str, Any]) -> Tuple[bool, Optional[str]]:
    """
    Validates user registration and profile update payloads.
    Returns (is_valid, error_message)
    """
    if not data:
        return False, "Данные запроса пусты"

    # 1. Validate first_name
    first_name = data.get("first_name")
    if not first_name or not isinstance(first_name, str) or len(first_name.strip()) < 2:
        return False, "Имя должно содержать минимум 2 символа"

    # 2. Validate group_prefix
    group_prefix = data.get("group_prefix")
    is_valid_group, sanitized_group = validate_group(group_prefix)
    if not is_valid_group:
        return False, "Неверный формат группы. Используйте шаблон ХДБ-ГГ-НН, например ИДБ-23-07. Направления: И, М, А, К, Э."

    # 3. Validate skills
    skills = data.get("skills")
    if not skills:
        return False, "Необходимо указать хотя бы один навык"
    if isinstance(skills, str):
        # Convert comma-separated string to list
        skills = [s.strip() for s in skills.split(",") if s.strip()]
        data["skills"] = skills
    if not isinstance(skills, list) or len(skills) == 0:
        return False, "Навыки должны быть переданы списком"
    
    for skill in skills:
        if not isinstance(skill, str) or len(skill.strip()) < 1:
            return False, "Каждый навык должен быть непустой строкой"

    # 4. Validate goals
    goals = data.get("goals")
    if not goals:
        return False, "Необходимо указать цели"
    if isinstance(goals, str):
        goals = [g.strip() for g in goals.split(",") if g.strip()]
        data["goals"] = goals
    if not isinstance(goals, list) or len(goals) == 0:
        return False, "Цели должны быть переданы списком"

    # 5. Validate bio (optional)
    bio = data.get("bio")
    if bio and not isinstance(bio, str):
        return False, "Описание должно быть строкой"
    if bio and len(bio.strip()) > 500:
        return False, "Описание не должно превышать 500 символов"

    return True, None
