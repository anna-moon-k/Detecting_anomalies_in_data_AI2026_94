"""Сервис JWT-авторизации: хэш паролей, выдача и проверка токенов."""

from datetime import UTC
from datetime import datetime
from datetime import timedelta

import bcrypt
import jwt

from detecting_anomalies.core.config import Settings
from detecting_anomalies.core.config import get_settings


class AuthService:
    """Работа с паролями (bcrypt) и JWT."""

    def __init__(self, settings: Settings | None = None) -> None:
        """Сохраняет настройки JWT (secret, algorithm, expire minutes)."""
        self.settings = settings or get_settings()
        self.secret_key = self.settings.jwt_secret_key
        self.algorithm = self.settings.jwt_algorithm
        self.expire_minutes = self.settings.access_token_expire_minutes

    def hash_password(self, password: str) -> str:
        """Хэширует пароль пользователя."""
        salt = bcrypt.gensalt()
        hashed = bcrypt.hashpw(password.encode("utf-8"), salt)
        return hashed.decode("utf-8")

    def verify_password(self, plain_password: str, hashed_password: str) -> bool:
        """Проверяет, соответствует ли введённый пароль сохранённому хэшу."""
        return bcrypt.checkpw(
            plain_password.encode("utf-8"),
            hashed_password.encode("utf-8"),
        )

    def create_access_token(self, username: str) -> str:
        """Создаёт JWT access-токен для пользователя."""
        expire = datetime.now(UTC) + timedelta(minutes=self.expire_minutes)
        payload = {"sub": username, "exp": expire}
        return jwt.encode(payload, self.secret_key, algorithm=self.algorithm)

    def verify_access_token(self, token: str) -> str:
        """Проверяет JWT и возвращает username (sub)."""
        try:
            payload = jwt.decode(
                token,
                self.secret_key,
                algorithms=[self.algorithm],
            )
            username: object = payload.get("sub")
            if not isinstance(username, str):
                raise ValueError("Invalid token: missing subject")
            return username
        except jwt.ExpiredSignatureError as exc:
            raise ValueError("Token has expired") from exc
        except jwt.InvalidTokenError as exc:
            raise ValueError("Invalid token") from exc


auth_service = AuthService()
