from __future__ import annotations

from backend.app.memory.redactor import redact_sensitive_text


def test_redacts_secrets_and_pii() -> None:
    raw = (
        "psql postgresql://np_app:SuperSecretPass99@payments-db.internal:5432/payments "
        "Authorization: Bearer abc123XYZtoken== "
        "GROQ=YOUR_GROQ_API_KEY "
        "HS=hsk_abcdefghijklmnopqrstuvwxyz123456 "
        "jwt=eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiIxMjM0NTYifQ.signaturepart123 "
        "contact=alice.morgan@northwindpay.com card=4111-2222-3333-4444"
    )
    cleaned, count = redact_sensitive_text(raw)
    assert count >= 6
    assert "SuperSecretPass99" not in cleaned
    assert "abc123XYZtoken" not in cleaned
    assert "YOUR_GROQ_API_KEY" not in cleaned
    assert "hsk_abcdefghijklmnopqrstuvwxyz" not in cleaned
    assert "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9" not in cleaned
    assert "alice.morgan@northwindpay.com" not in cleaned
    assert "4111-2222-3333-4444" not in cleaned
