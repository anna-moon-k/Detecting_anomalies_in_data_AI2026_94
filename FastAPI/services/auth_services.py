"""Сервис JWT-авторизации: хэш паролей, выдача и проверка токенов."""

from datetime import UTC, datetime, timedelta

import bcrypt
import jwt

from core.config import Settings, get_settings


class AuthService:
    """Работа с паролями и JWT.

    Все секреты и сроки жизни токена берутся из Settings (переменные окружения).
    Хэш пароля — SHA-256 (для учебного проекта; в проде лучше bcrypt/argon2).
    """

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
        """Создаёт JWT access-токен для пользователя.

        В payload:
        - sub: имя пользователя
        - exp: время истечения (UTC)
        """
        expire = datetime.now(UTC) + timedelta(minutes=self.expire_minutes)
        payload = {"sub": username, "exp": expire}
        token: str = jwt.encode(payload, self.secret_key, algorithm=self.algorithm)
        return token

    def verify_access_token(self, token: str) -> str:
        """Проверяет JWT и возвращает username (sub).

        Бросает ValueError, если токен просрочен, битый или без sub.
        """
        try:
            payload = jwt.decode(
                token,
                self.secret_key,
                algorithms=[self.algorithm],
            )
            username: str | None = payload.get("sub")
            if username is None:
                raise ValueError("Invalid token: missing subject")
            return username
        except jwt.ExpiredSignatureError as exc:
            raise ValueError("Token has expired") from exc
        except jwt.InvalidTokenError as exc:
            raise ValueError("Invalid token") from exc


auth_service = AuthService()
