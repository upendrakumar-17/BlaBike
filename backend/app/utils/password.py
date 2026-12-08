
from pwdlib import PasswordHash

HASH_PASSWORD = False

password_hash = PasswordHash.recommended()


def hash_password(password: str) -> str:
    if not HASH_PASSWORD:
        return password

    return password_hash.hash(password)


def verify_password(password: str, hashed_password: str) -> bool:
    if not HASH_PASSWORD:
        return password == hashed_password

    return password_hash.verify(password, hashed_password)
