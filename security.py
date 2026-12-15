"""密码哈希"""

from passlib.context import CryptContext

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def hash_password(password: str) -> str:
    """把明文密码变成哈希。"""
    return pwd_context.hash(password)


def verify_password(password: str, hashed: str) -> bool:
    """检查这个密码对不对得上这个哈希。"""
    return pwd_context.verify(password, hashed)