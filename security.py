"""密码哈希与令牌"""

import os
from datetime import datetime, timedelta, timezone

import jwt
from passlib.context import CryptContext

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

# 生产环境必须通过环境变量提供；本地开发用这个默认值兜底。
DEV_SECRET_KEY = "dev-only-change-me-please-32-bytes-minimum-2026"

SECRET_KEY = os.environ.get("SECRET_KEY", DEV_SECRET_KEY)
ALGORITHM = "HS256"
TOKEN_EXPIRE_MINUTES = int(os.environ.get("TOKEN_EXPIRE_MINUTES", "30"))


def hash_password(password: str) -> str:
    """把明文密码变成哈希。"""
    return pwd_context.hash(password)


def verify_password(password: str, hashed: str) -> bool:
    """检查这个密码对不对得上这个哈希。"""
    return pwd_context.verify(password, hashed)


def create_access_token(username: str) -> str:
    """给这个用户签一张 30 分钟有效的通行证。"""
    payload = {
        "sub": username,
        "exp": datetime.now(timezone.utc) + timedelta(minutes=TOKEN_EXPIRE_MINUTES),
    }
    return jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)


def decode_access_token(token: str) -> str | None:
    """验这张通行证。真的就返回用户名，假的/过期的返回 None。"""
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        return payload["sub"]
    except jwt.InvalidTokenError:
        return None