import json
import logging
from datetime import datetime, timedelta
from typing import List, Dict, Any, Tuple
from backend.database import get_db_connection
from backend.models import User, Match
from backend.ai_client import ai_client
from backend.config import Config

logger = logging.getLogger("stankinhub.ai_matcher")

class AIMatcher:
    @staticmethod
    def get_cached_matches(user_id: int) -> List[Dict[str, Any]]:
        """
        Retrieves cached matches for a user if they were calculated within the last 6 hours.
        Matches are symmetric; user_id can be in either user_id_1 or user_id_2.
        """
        conn = get_db_connection()
        cursor = conn.cursor()
        
        cache_limit = datetime.now() - timedelta(hours=Config.MATCH_CACHE_HOURS)
        cursor.execute("""
            SELECT m.*, u.id as match_user_id, u.telegram_id, u.username, u.first_name, u.last_name, 
                   u.group_prefix, u.skills, u.goals, u.bio, u.telegram_photo_url
            FROM matches_cache m
            JOIN users u ON u.id = CASE WHEN m.user_id_1 = ? THEN m.user_id_2 ELSE m.user_id_1 END
            WHERE (m.user_id_1 = ? OR m.user_id_2 = ?) AND m.calculated_at >= ?
            ORDER BY m.score DESC
        """, (user_id, user_id, user_id, cache_limit.strftime("%Y-%m-%d %H:%M:%S")))
        
        rows = cursor.fetchall()
        conn.close()

        matches = []
        for r in rows:
            # Reconstruct the user object
            match_user = {
                "id": r["match_user_id"],
                "telegram_id": r["telegram_id"],
                "username": r["username"],
                "first_name": r["first_name"],
                "last_name": r["last_name"],
                "group_prefix": r["group_prefix"],
                "skills": json.loads(r["skills"]) if r["skills"] else [],
                "goals": json.loads(r["goals"]) if r["goals"] else [],
                "bio": r["bio"],
                "telegram_photo_url": r["telegram_photo_url"]
            }
            matches.append({
                "score": r["score"],
                "explanation": r["explanation"],
                "calculated_at": r["calculated_at"],
                "user": match_user
            })
            
        return matches

    @classmethod
    def save_matches_to_cache(cls, user_id: int, matches: List[Dict[str, Any]]):
        """
        Saves calculated matches to the database cache.
        Enforces user_id_1 < user_id_2 to keep symmetry.
        """
        conn = get_db_connection()
        cursor = conn.cursor()
        
        now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        for match in matches:
            u1 = min(user_id, match["user_id"])
            u2 = max(user_id, match["user_id"])
            
            cursor.execute("""
                INSERT INTO matches_cache (user_id_1, user_id_2, score, explanation, calculated_at)
                VALUES (?, ?, ?, ?, ?)
                ON CONFLICT(user_id_1, user_id_2) DO UPDATE SET
                    score = excluded.score,
                    explanation = excluded.explanation,
                    calculated_at = excluded.calculated_at
            """, (u1, u2, match["score"], match["explanation"], now_str))
            
        conn.commit()
        conn.close()

    @classmethod
    def run_fallback_matching(cls, current_user: User, other_users: List[User]) -> List[Dict[str, Any]]:
        """
        Fallback scoring algorithm if Ollama is unavailable.
        Uses skill overlaps, group alignments, and goal intersections to calculate scores.
        """
        logger.info(f"Running fallback matching algorithm for user: {current_user.first_name}")
        matches = []
        
        for other in other_users:
            if other.id == current_user.id:
                continue

            score = 40  # Baseline score

            # 1. Skill overlap (+15% per skill, max 40%)
            shared_skills = list(set(current_user.skills).intersection(set(other.skills)))
            skill_bonus = len(shared_skills) * 15
            score += min(skill_bonus, 40)

            # 2. Complementary skills (e.g. one does Design, one does Python)
            complementary = 0
            curr_skills_lower = [s.lower() for s in current_user.skills]
            other_skills_lower = [s.lower() for s in other.skills]
            
            # Web front + back matching
            if any(s in curr_skills_lower for s in ["python", "flask", "backend"]) and any(s in other_skills_lower for s in ["javascript", "html", "css", "figma", "frontend"]):
                complementary += 15
            elif any(s in curr_skills_lower for s in ["javascript", "html", "css", "figma", "frontend"]) and any(s in other_skills_lower for s in ["python", "flask", "backend"]):
                complementary += 15
                
            # Engineer + Programmer
            if any(s in curr_skills_lower for s in ["solidworks", "компас-3d", "cad"]) and any(s in other_skills_lower for s in ["python", "c++", "programming"]):
                complementary += 15
            elif any(s in curr_skills_lower for s in ["python", "c++", "programming"]) and any(s in other_skills_lower for s in ["solidworks", "компас-3d", "cad"]):
                complementary += 15
                
            score += min(complementary, 20)

            # 3. Direction check (+15% for same direction prefix, e.g. ИДБ <-> ИДБ)
            curr_dir = current_user.group_prefix[0] if current_user.group_prefix else ""
            other_dir = other.group_prefix[0] if other.group_prefix else ""
            if curr_dir and other_dir:
                if curr_dir == other_dir:
                    score += 15
                # IT + automation or engineering + economy partnerships
                elif (curr_dir == "И" and other_dir == "А") or (curr_dir == "А" and other_dir == "И"):
                    score += 10
                elif (curr_dir == "И" and other_dir == "Э") or (curr_dir == "Э" and other_dir == "И"):
                    score += 10

            # 4. Goals alignment (+10% per overlapping goal keywords)
            goal_bonus = 0
            curr_goals_lower = [g.lower() for g in current_user.goals]
            other_goals_lower = [g.lower() for g in other.goals]
            
            # Simple keyword match
            keywords = ["стартап", "команд", "хакатон", "наук", "проект", "учеб", "опыт"]
            for kw in keywords:
                if any(kw in cg for cg in curr_goals_lower) and any(kw in og for og in other_goals_lower):
                    goal_bonus += 10
            
            score += min(goal_bonus, 20)
            score = min(score, 100)  # Bound to 100%

            # Build human explanation
            explanation_parts = []
            if shared_skills:
                explanation_parts.append(f"Вы оба интересуетесь {', '.join(shared_skills)}.")
            
            if curr_dir == other_dir and curr_dir:
                dir_name = {"И": "IT-направления", "М": "Машиностроения", "А": "Автоматизации", "К": "Компьютерных систем", "Э": "Экономики"}.get(curr_dir, "одного направления")
                explanation_parts.append(f"Вы учитесь на одной кафедре {dir_name}, что упростит совместную работу.")
            
            if complementary > 0:
                explanation_parts.append("Ваши навыки отлично дополняют друг друга для создания полноценного проекта.")

            if goal_bonus > 0:
                explanation_parts.append("У вас схожие цели — развитие проектов, создание команд и академическая деятельность.")

            if not explanation_parts:
                explanation_parts.append("У вас хороший баланс интересов и высокая мотивация к развитию в Станкине.")

            explanation = " ".join(explanation_parts) + f" (Подобрано локальным алгоритмом СтанкинHub с совпадением {score}%)."

            matches.append({
                "user_id": other.id,
                "score": score,
                "explanation": explanation
            })
            
        # Sort by score descending and return top 5
        matches.sort(key=lambda x: x["score"], reverse=True)
        return matches[:5]

    @classmethod
    def get_matches_for_user(cls, user_id: int) -> List[Dict[str, Any]]:
        """
        Public method to get matches. Checks cache first, then computes via Ollama,
        with fallback to localized keyword scoring if Ollama is offline.
        """
        # 1. Check database cache
        cached = cls.get_cached_matches(user_id)
        if cached:
            logger.info(f"Returning {len(cached)} cached matches for user ID {user_id}.")
            return cached

        # 2. Get all other students from DB
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM users WHERE id != ?", (user_id,))
        users_rows = cursor.fetchall()
        
        cursor.execute("SELECT * FROM users WHERE id = ?", (user_id,))
        curr_row = cursor.fetchone()
        conn.close()

        if not curr_row or not users_rows:
            return []

        current_user = User.from_row(curr_row)
        other_users = [User.from_row(r) for r in users_rows]

        # 3. Try to calculate matches using AI Client if available
        calculated_matches = []
        is_ai_available = bool(Config.GEMINI_API_KEY) or bool(Config.OPENAI_API_KEY) or ollama_client.is_healthy
        if is_ai_available:
            logger.info(f"AI is available. Formulating matching query for {current_user.first_name}...")
            
            # Compose payload representing students to limit context size
            # We only send candidates that share at least some tags or are relevant
            # In a small system (<100 students) we can send all or top filtered ones
            # Let's filter top 10 potential candidates via quick score, then ask Ollama to explain
            pre_scored = cls.run_fallback_matching(current_user, other_users)
            top_candidate_ids = [m["user_id"] for m in pre_scored]
            top_candidates = [u for u in other_users if u.id in top_candidate_ids]

            # Build detailed prompt in Russian with Станкин context
            prompt = f"""
Даны профили студентов МГТУ "Станкин" для подбора матчей.
Целевой студент (для кого ищем):
Имя: {current_user.first_name} {current_user.last_name or ''}
Группа: {current_user.group_prefix}
Навыки: {', '.join(current_user.skills)}
Цели: {', '.join(current_user.goals)}
О себе (Био): {current_user.bio or 'Не указано'}

Кандидаты:
"""
            for i, u in enumerate(top_candidates):
                prompt += f"""
---
Кандидат #{i+1}
ID: {u.id}
Имя: {u.first_name} {u.last_name or ''}
Группа: {u.group_prefix}
Навыки: {', '.join(u.skills)}
Цели: {', '.join(u.goals)}
О себе (Био): {u.bio or 'Не указано'}
"""
            
            prompt += """
Задание: Найди до 5 наиболее подходящих кандидатов для целевого студента.
Ответь СТРОГО в формате JSON без какого-либо дополнительного текста, вступления или заключения.
Используй следующий шаблон JSON:
{
  "matches": [
    {
      "user_id": <id кандидата>,
      "score": <процент совпадения от 0 до 100>,
      "explanation": "<краткое живое дружелюбное объяснение на русском языке почему именно этот человек подходит целевому студенту. Упомяни Станкин, общие интересы, навыки и направления, пиши разговорным языком без канцеляризмов>"
    }
  ]
}
"""

            system_prompt = (
                "Ты AI-ассистент платформы StankinHub — профессиональной сети для студентов МГТУ Станкин. "
                "Твоя цель — подбирать наиболее подходящих людей на основе их навыков и учебных целей. "
                "Ответ должен содержать ТОЛЬКО JSON объект с массивом matches. Каждое совпадение должно иметь: "
                "user_id, score (от 0 до 100) и explanation (подробное объяснение на живом, дружелюбном русском языке о том, "
                "почему эти студенты подходят друг другу, с упоминанием их конкретных навыков, общих целей или дополняющих компетенций). "
                "Никакого текста до и после JSON."
            )

            # Generate request via AI Client
            ai_response = ai_client.generate(prompt, system_prompt=system_prompt, format_json=True)
            
            if ai_response:
                try:
                    # Parse the JSON response safely
                    parsed = json.loads(ai_response)
                    raw_matches = parsed.get("matches", [])
                    
                    # Convert to required format
                    for rm in raw_matches:
                        uid = int(rm.get("user_id"))
                        score = int(rm.get("score", 50))
                        expl = rm.get("explanation", "Отличное совпадение на основе навыков.")
                        
                        # Validate the student exists in candidates
                        if any(u.id == uid for u in other_users):
                            calculated_matches.append({
                                "user_id": uid,
                                "score": score,
                                "explanation": expl
                            })
                    logger.info("Successfully parsed matches calculated by AI Client.")
                except Exception as ex:
                    logger.error(f"Failed to parse AI Client JSON response: {str(ex)}. Response was: {ai_response}")
                    calculated_matches = []

        # 4. Fallback if AI Client failed or returned empty results
        if not calculated_matches:
            calculated_matches = cls.run_fallback_matching(current_user, other_users)

        # 5. Cache and return the matches
        cls.save_matches_to_cache(user_id, calculated_matches)
        
        # Reload from DB to ensure format is identical to cached entries
        return cls.get_cached_matches(user_id)
