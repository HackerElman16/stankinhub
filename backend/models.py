from dataclasses import dataclass, field
from typing import List, Optional
from datetime import datetime
import json

@dataclass
class User:
    id: Optional[int]
    telegram_id: int
    first_name: str
    group_prefix: str  # Format: ХДБ-ГГ-НН
    skills: List[str]  # List of skills
    goals: List[str]   # List of goals or plain text goals
    username: Optional[str] = None
    last_name: Optional[str] = None
    bio: Optional[str] = None
    telegram_photo_url: Optional[str] = None
    is_admin: bool = False
    created_at: Optional[str] = None

    @classmethod
    def from_row(cls, row):
        """Converts a SQLite database row to a User object."""
        if not row:
            return None
        
        # Safely parse skills and goals JSON strings
        try:
            skills = json.loads(row["skills"]) if row["skills"] else []
        except Exception:
            skills = [s.strip() for s in row["skills"].split(",")] if row["skills"] else []

        try:
            goals = json.loads(row["goals"]) if row["goals"] else []
        except Exception:
            goals = [row["goals"]] if row["goals"] else []

        return cls(
            id=row["id"],
            telegram_id=row["telegram_id"],
            username=row["username"],
            first_name=row["first_name"],
            last_name=row["last_name"],
            group_prefix=row["group_prefix"],
            skills=skills,
            goals=goals,
            bio=row["bio"],
            telegram_photo_url=row["telegram_photo_url"],
            is_admin=bool(row["is_admin"]),
            created_at=row["created_at"]
        )

    def to_dict(self):
        """Converts User object to a JSON-serializable dictionary."""
        return {
            "id": self.id,
            "telegram_id": self.telegram_id,
            "username": self.username,
            "first_name": self.first_name,
            "last_name": self.last_name,
            "group_prefix": self.group_prefix,
            "skills": self.skills,
            "goals": self.goals,
            "bio": self.bio,
            "telegram_photo_url": self.telegram_photo_url,
            "is_admin": self.is_admin,
            "created_at": self.created_at
        }

@dataclass
class Match:
    user_id_1: int
    user_id_2: int
    score: int
    explanation: str
    calculated_at: Optional[str] = None

    @classmethod
    def from_row(cls, row):
        """Converts a SQLite database row to a Match object."""
        if not row:
            return None
        return cls(
            user_id_1=row["user_id_1"],
            user_id_2=row["user_id_2"],
            score=row["score"],
            explanation=row["explanation"],
            calculated_at=row["calculated_at"]
        )

    def to_dict(self):
        """Converts Match object to a JSON-serializable dictionary."""
        return {
            "user_id_1": self.user_id_1,
            "user_id_2": self.user_id_2,
            "score": self.score,
            "explanation": self.explanation,
            "calculated_at": self.calculated_at
        }

@dataclass
class Notification:
    id: Optional[int]
    user_id: int
    title: str
    message: str
    is_read: bool = False
    created_at: Optional[str] = None

    @classmethod
    def from_row(cls, row):
        """Converts a SQLite database row to a Notification object."""
        if not row:
            return None
        return cls(
            id=row["id"],
            user_id=row["user_id"],
            title=row["title"],
            message=row["message"],
            is_read=bool(row["is_read"]),
            created_at=row["created_at"]
        )

    def to_dict(self):
        """Converts Notification object to a JSON-serializable dictionary."""
        return {
            "id": self.id,
            "user_id": self.user_id,
            "title": self.title,
            "message": self.message,
            "is_read": self.is_read,
            "created_at": self.created_at
        }
