import pytest

from app.learn import router


@pytest.fixture(autouse=True)
def fake_today(monkeypatch):
    """Os testes simulam datas com `X-Fake-Today` (desligado fora dos testes)."""
    monkeypatch.setattr(router, "ALLOW_FAKE_TODAY", True)
