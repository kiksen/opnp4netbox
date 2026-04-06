from passlib.hash import argon2


class PasswordHash:
    @staticmethod
    def hash_password(password_clear: str) -> str:
        return argon2.hash(password_clear)

    @staticmethod
    def verify_password(password_clear: str, password_hashed: str) -> bool:
        return argon2.verify(password_clear, password_hashed)
