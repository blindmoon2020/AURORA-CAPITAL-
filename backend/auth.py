"""AURORA CAPITAL — JWT Authentication System"""

from datetime import datetime, timedelta
from typing import Optional, Dict, Any
import hashlib
import secrets
import json

class User:
    def __init__(self, user_id: str, email: str, password_hash: str,
                 full_name: str = "", risk_profile: str = "MODERATE",
                 kyc_level: str = "UNVERIFIED", created_at: datetime = None):
        self.user_id = user_id
        self.email = email
        self.password_hash = password_hash
        self.full_name = full_name
        self.risk_profile = risk_profile
        self.kyc_level = kyc_level
        self.created_at = created_at or datetime.now()
        self.last_login: Optional[datetime] = None
        self.preferences: Dict[str, Any] = {
            "language": "en",
            "theme": "dark",
            "currency": "USD",
            "notifications": True,
            "watchlist": [],
            "alerts": []
        }
        self.trades: list = []
        self.assessment: Optional[Dict] = None

    def to_dict(self):
        return {
            "user_id": self.user_id,
            "email": self.email,
            "full_name": self.full_name,
            "risk_profile": self.risk_profile,
            "kyc_level": self.kyc_level,
            "created_at": self.created_at.isoformat(),
            "last_login": self.last_login.isoformat() if self.last_login else None,
            "preferences": self.preferences,
            "trades": self.trades,
            "assessment": self.assessment
        }

    def to_public_dict(self):
        return {
            "user_id": self.user_id,
            "email": self.email,
            "full_name": self.full_name,
            "risk_profile": self.risk_profile,
            "kyc_level": self.kyc_level,
            "created_at": self.created_at.isoformat(),
            "preferences": self.preferences
        }

class JWTManager:
    def __init__(self, secret_key: str = None):
        self.secret_key = secret_key or secrets.token_urlsafe(32)
        self.token_expiry_hours = 24

    def generate_token(self, user: User) -> str:
        payload = {
            "user_id": user.user_id,
            "email": user.email,
            "iat": datetime.now().isoformat(),
            "exp": (datetime.now() + timedelta(hours=self.token_expiry_hours)).isoformat(),
            "kyc_level": user.kyc_level,
            "risk_profile": user.risk_profile
        }
        token_data = json.dumps(payload)
        signature = hashlib.sha256(f"{token_data}{self.secret_key}".encode()).hexdigest()
        return f"{token_data}:{signature}"

    def verify_token(self, token: str) -> Optional[Dict[str, Any]]:
        try:
            token_data, signature = token.rsplit(":", 1)
            expected_sig = hashlib.sha256(f"{token_data}{self.secret_key}".encode()).hexdigest()
            if signature != expected_sig:
                return None
            payload = json.loads(token_data)
            exp = datetime.fromisoformat(payload["exp"])
            if datetime.now() > exp:
                return None
            return payload
        except Exception:
            return None

class UserRepository:
    def __init__(self):
        self.users: Dict[str, User] = {}

    def create_user(self, email: str, password: str, full_name: str = "") -> User:
        user_id = secrets.token_hex(8)
        password_hash = hashlib.sha256(password.encode()).hexdigest()
        user = User(user_id, email, password_hash, full_name)
        self.users[user_id] = user
        return user

    def get_user_by_email(self, email: str) -> Optional[User]:
        for user in self.users.values():
            if user.email == email:
                return user
        return None

    def get_user_by_id(self, user_id: str) -> Optional[User]:
        return self.users.get(user_id)

class AuthManager:
    def __init__(self):
        self.jwt = JWTManager()
        self.repo = UserRepository()

    def register(self, email: str, password: str, full_name: str = "") -> Dict[str, Any]:
        if self.repo.get_user_by_email(email):
            return {"success": False, "error": "Email already registered"}
        user = self.repo.create_user(email, password, full_name)
        token = self.jwt.generate_token(user)
        return {"success": True, "user": user.to_public_dict(), "token": token}

    def login(self, email: str, password: str) -> Dict[str, Any]:
        user = self.repo.get_user_by_email(email)
        if not user:
            return {"success": False, "error": "User not found"}
        password_hash = hashlib.sha256(password.encode()).hexdigest()
        if password_hash != user.password_hash:
            return {"success": False, "error": "Invalid password"}
        user.last_login = datetime.now()
        token = self.jwt.generate_token(user)
        return {"success": True, "user": user.to_public_dict(), "token": token}

    def get_current_user(self, token: str) -> Optional[User]:
        payload = self.jwt.verify_token(token)
        if not payload:
            return None
        return self.repo.get_user_by_id(payload["user_id"])

    def update_preferences(self, user_id: str, preferences: Dict[str, Any]) -> Dict[str, Any]:
        user = self.repo.get_user_by_id(user_id)
        if not user:
            return {"success": False, "error": "User not found"}
        user.preferences.update(preferences)
        return {"success": True, "preferences": user.preferences}

auth_manager = AuthManager()