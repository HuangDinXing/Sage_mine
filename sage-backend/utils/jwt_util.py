import datetime
from typing import Any

from jose import JWTError
from jose.jwt import decode as jwt_decode
from jose.jwt import encode as jwt_encode

from exceptions.exceptions import AuthenticationError
from utils.config import Config


class JWTUtil:
    def __init__(self, config: Config):
        self.config = config

    def create_access_token(self, data: dict[str, Any]) -> str:
        to_encode = data.copy()

        expire = datetime.datetime.now(datetime.UTC) + datetime.timedelta(
            minutes=self.config.access_token_expire_minutes,
        )

        to_encode.update({"exp": expire, "type": "access"})

        return jwt_encode(
            to_encode,
            self.config.jwt_secret_key,
            algorithm=self.config.jwt_algorithm,
        )

    def create_refresh_token(self, data: dict[str, Any]) -> str:
        to_encode = data.copy()

        expire = datetime.datetime.now(datetime.UTC) + datetime.timedelta(
            days=self.config.refresh_token_expire_days,
        )

        to_encode.update({"exp": expire, "type": "refresh"})

        return jwt_encode(
            to_encode,
            self.config.jwt_secret_key,
            algorithm=self.config.jwt_algorithm,
        )

    def create_reset_token(self, data: dict[str, Any]) -> str:
        to_encode = data.copy()

        expire = datetime.datetime.now(datetime.UTC) + datetime.timedelta(hours=1)

        to_encode.update({"exp": expire, "type": "password_reset"})

        return jwt_encode(
            to_encode,
            self.config.jwt_secret_key,
            algorithm=self.config.jwt_algorithm,
        )

    def verify_token(self, token: str, token_type: str) -> dict[str, Any]:
        try:
            payload: dict[str, Any] = jwt_decode(
                token,
                self.config.jwt_secret_key,
                algorithms=[self.config.jwt_algorithm],
            )
        except JWTError as e:
            raise AuthenticationError(message="Could not validate credentials") from e

        if payload.get("type") != token_type:
            raise AuthenticationError(message="Invalid token type")

        return payload
