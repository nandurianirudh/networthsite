"""
Encryption utilities for storing sensitive tokens (Kite access token) at rest.
Uses Fernet symmetric encryption (AES-128-CBC + HMAC).
"""

from cryptography.fernet import Fernet
from app.config import get_settings

settings = get_settings()


def _get_fernet() -> Fernet:
    key = settings.encryption_key
    if not key:
        # Dev fallback — generate an ephemeral key. In production, ENCRYPTION_KEY must be set.
        return Fernet(Fernet.generate_key())
    return Fernet(key.encode() if isinstance(key, str) else key)


def encrypt(plaintext: str) -> str:
    """Encrypt a string and return base64-encoded ciphertext."""
    f = _get_fernet()
    return f.encrypt(plaintext.encode()).decode()


def decrypt(ciphertext: str) -> str:
    """Decrypt a base64-encoded ciphertext and return plaintext."""
    f = _get_fernet()
    return f.decrypt(ciphertext.encode()).decode()
