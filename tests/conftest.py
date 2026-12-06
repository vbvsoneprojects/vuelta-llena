"""Los tests corren siempre en modo simulado: no gastan créditos ni dependen de internet."""
import pytest

from app.config import settings


@pytest.fixture(autouse=True)
def _modo_simulado(monkeypatch):
    for flag in ("MOCK_LLM", "MOCK_VOICE", "MOCK_CALLS", "MOCK_WHATSAPP", "MOCK_CROMA", "MOCK_SCRAPING"):
        monkeypatch.setattr(settings, flag, True)
    monkeypatch.setattr(settings, "TWILIO_AUTH_TOKEN", "")
