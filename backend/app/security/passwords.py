from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerifyMismatchError


password_hasher = PasswordHasher()


def hash_password(password: str) -> str:
    return password_hasher.hash(password)


def verify_password(password: str, password_hash: str) -> bool:
    try:
        return password_hasher.verify(password_hash, password)
    except (VerifyMismatchError, InvalidHashError):
        return False


def verify_password_status(password: str, password_hash: str) -> tuple[bool, bool]:
    try:
        valid = password_hasher.verify(password_hash, password)
        needs_rehash = password_hasher.check_needs_rehash(password_hash)
        return valid, needs_rehash
    except (VerifyMismatchError, InvalidHashError):
        return False, False

