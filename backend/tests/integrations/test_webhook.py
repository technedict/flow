import pytest
from app.modules.integrations.webhook_delivery import sign_payload, verify_signature


def test_sign_and_verify():
    payload = {"event": "task.created", "data": {"id": "123"}}
    secret = "test-secret"
    signature = sign_payload(payload, secret)
    assert verify_signature(payload, secret, signature) is True


def test_verify_wrong_signature():
    payload = {"event": "task.created"}
    assert verify_signature(payload, "secret", "wrong-sig") is False
