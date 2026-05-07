import random
import string

from core.redis_client import redis_client

OTP_TTL = 600  # 10 minutes
_PREFIX = "otp:"


def generate_otp(length: int = 6) -> str:
    return "".join(random.choices(string.digits, k=length))


def store_otp(user_id: str, otp: str) -> None:
    """Store OTP in Redis with a 10-minute TTL, overwriting any previous OTP."""
    redis_client.setex(f"{_PREFIX}{user_id}", OTP_TTL, otp)


def verify_and_clear_otp(user_id: str, otp: str) -> bool:
    """Validate OTP and atomically remove it on success — returns True if valid."""
    key = f"{_PREFIX}{user_id}"
    stored = redis_client.get(key)
    if stored and stored == otp:
        redis_client.delete(key)
        return True
    return False
