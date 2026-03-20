from __future__ import annotations

import pytest
from jose import jwt

from app.services.auth_service import (
    ALGORITHM,
    create_jwt,
    decrypt_token,
    encrypt_token,
    verify_jwt,
)


class TestJWT:
    def test_create_and_verify(self):
        user_id = "test-user-123"
        token = create_jwt(user_id)
        payload = verify_jwt(token)
        assert payload["sub"] == user_id
        assert "exp" in payload
        assert "iat" in payload

    def test_verify_invalid_token(self):
        with pytest.raises(Exception):
            verify_jwt("invalid-token")

    def test_verify_wrong_secret(self):
        user_id = "test-user-123"
        token = jwt.encode({"sub": user_id}, "wrong-secret", algorithm=ALGORITHM)
        with pytest.raises(Exception):
            verify_jwt(token)


class TestFernetEncryption:
    def test_encrypt_decrypt(self):
        plaintext = "notion-token-abc123"
        encrypted = encrypt_token(plaintext)
        assert encrypted != plaintext
        decrypted = decrypt_token(encrypted)
        assert decrypted == plaintext

    def test_different_ciphertext_each_time(self):
        plaintext = "same-token"
        e1 = encrypt_token(plaintext)
        e2 = encrypt_token(plaintext)
        assert e1 != e2  # Fernet uses timestamp + random IV
        assert decrypt_token(e1) == decrypt_token(e2) == plaintext
