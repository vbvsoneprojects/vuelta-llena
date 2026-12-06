"""Configuración leída desde .env. Todo lo externo es opcional: sin claves, todo corre en modo mock."""
import os
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
load_dotenv(ROOT / ".env")


def _bool(name: str, default: bool = True) -> bool:
    return os.getenv(name, str(default)).strip().lower() in ("1", "true", "yes", "si", "sí")


def _str(name: str, default: str = "") -> str:
    return os.getenv(name, default).strip()


class Settings:
    MOCK_LLM = _bool("MOCK_LLM")
    MOCK_VOICE = _bool("MOCK_VOICE")
    MOCK_CALLS = _bool("MOCK_CALLS")

    LLM_BASE_URL = _str("LLM_BASE_URL", "https://api.mistral.ai/v1")
    LLM_API_KEY = _str("LLM_API_KEY")
    LLM_MODEL = _str("LLM_MODEL", "mistral-small-latest")
    LLM_VISION_MODEL = _str("LLM_VISION_MODEL")

    ELEVENLABS_API_KEY = _str("ELEVENLABS_API_KEY")
    ELEVENLABS_VOICE_ID = _str("ELEVENLABS_VOICE_ID")
    ELEVENLABS_STT_MODEL = _str("ELEVENLABS_STT_MODEL", "scribe_v3")
    ELEVENLABS_TTS_MODEL = _str("ELEVENLABS_TTS_MODEL", "eleven_multilingual_v2")
    ELEVENLABS_AGENT_ID = _str("ELEVENLABS_AGENT_ID")
    ELEVENLABS_AGENT_PHONE_NUMBER_ID = _str("ELEVENLABS_AGENT_PHONE_NUMBER_ID")
    ELEVENLABS_WEBHOOK_SECRET = _str("ELEVENLABS_WEBHOOK_SECRET")

    TWILIO_ACCOUNT_SID = _str("TWILIO_ACCOUNT_SID")
    TWILIO_AUTH_TOKEN = _str("TWILIO_AUTH_TOKEN")
    TWILIO_WHATSAPP_FROM = _str("TWILIO_WHATSAPP_FROM", "whatsapp:+14155238886")
    TWILIO_VALIDATE_SIGNATURE = _bool("TWILIO_VALIDATE_SIGNATURE", True)
    MOCK_WHATSAPP = _bool("MOCK_WHATSAPP")

    TELEGRAM_BOT_TOKEN = _str("TELEGRAM_BOT_TOKEN")
    MOCK_TELEGRAM = _bool("MOCK_TELEGRAM")
    TELEGRAM_BOT_USER = _str("TELEGRAM_BOT_USER", "Vueltallena_demo_bot")

    AUTOPLAY = _bool("AUTOPLAY", False)
    MODO_REAL = _bool("MODO_REAL", False)   # arranca leyendo solo el grupo real de Telegram   # publicado: el grupo simulado arranca solo al iniciar
    ADMIN_TOKEN = _str("ADMIN_TOKEN")   # si está definido, los controles de la demo lo exigen (header X-Admin-Token)

    CROMA_API_KEY = _str("CROMA_API_KEY")
    CROMA_BASE_URL = _str("CROMA_BASE_URL", "https://api.croma.run")
    MOCK_CROMA = _bool("MOCK_CROMA")

    FIRECRAWL_API_KEY = _str("FIRECRAWL_API_KEY")
    FIRECRAWL_BASE_URL = _str("FIRECRAWL_BASE_URL", "https://api.firecrawl.dev")
    MOCK_SCRAPING = _bool("MOCK_SCRAPING")
    WEB_TIMEOUT_S = float(_str("WEB_TIMEOUT_S", "12"))   # tope de la búsqueda web dentro del flujo
    TEAM_PHONE_DUENO_CARGA = _str("TEAM_PHONE_DUENO_CARGA")
    TEAM_PHONE_CHOFER = _str("TEAM_PHONE_CHOFER")
    PUBLIC_BASE_URL = _str("PUBLIC_BASE_URL")

    PORT = int(_str("PORT", "8000"))
    DEMO_HORA = _str("DEMO_HORA", "15:00")   # vacío = hora real
    PLAYER_INTERVAL_S = float(_str("PLAYER_INTERVAL_S", "1.2"))
    NEGOTIATION_STEP_S = float(_str("NEGOTIATION_STEP_S", "2.2"))
    MAX_DESVIO_KM = float(_str("MAX_DESVIO_KM", "60"))
    CO2_KG_POR_KM = float(_str("CO2_KG_POR_KM", "0.8"))
    # Costos del chofer para cotizar (estimaciones; ajustables por camión)
    # Fuente oficial: CNE, Bencina en Línea (bencinaenlinea.cl), promedio nacional del diésel, diciembre 2026
    DIESEL_CLP_L = float(_str("DIESEL_CLP_L", "1500"))          # precio del petróleo por litro
    RENDIMIENTO_KM_L = float(_str("RENDIMIENTO_KM_L", "2.6"))   # estimación: km por litro de un camión cargado
    # Fuente oficial: tarifas Ruta 78 (autopistaruta78.cl/tarifas), camiones de más de dos ejes, horario normal:
    # suma de los 8 pórticos Santiago–San Antonio = $13.422 / ~111 km ≈ $121 por km
    TAG_CLP_KM = float(_str("TAG_CLP_KM", "121"))             # TAG de camión por km cargado
    DESGASTE_CLP_KM = float(_str("DESGASTE_CLP_KM", "380"))    # estimación: neumáticos, mantención, depreciación
    HORA_CHOFER_CLP = float(_str("HORA_CHOFER_CLP", "18000"))   # estimación: valor de la hora del chofer
    HORAS_CARGA_DESCARGA = float(_str("HORAS_CARGA_DESCARGA", "3"))
    FACTOR_FRIO = float(_str("FACTOR_FRIO", "1.2"))
    MARGEN = float(_str("MARGEN", "0.25"))
    DIESEL_CLP_LITRO = int(_str("DIESEL_CLP_LITRO", "1050"))   # precio de referencia del diésel
    PEAJE_CLP_KM = int(_str("PEAJE_CLP_KM", "45"))             # peajes promedio de camión por km cargado
    OPERACION_CLP_KM = int(_str("OPERACION_CLP_KM", "650"))    # neumáticos, mantención, seguro, sueldo y depreciación por km
    SIM_RESPUESTA_S = float(_str("SIM_RESPUESTA_S", "4"))   # cuánto tardan en responder los personajes simulados
    TWILIO_VALIDAR = _bool("TWILIO_VALIDAR", True)          # validar la firma de Twilio en el webhook
    DB_PATH = ROOT / _str("DB_PATH", "data/vuelta_llena.db")
    # Correo de confirmación (API HTTP: Railway bloquea SMTP). Brevo envía a cualquier destinatario con un
    # remitente verificado; Resend sin dominio propio solo envía al correo de su propia cuenta.
    BREVO_API_KEY = _str("BREVO_API_KEY")
    RESEND_API_KEY = _str("RESEND_API_KEY")
    EMAIL_FROM = _str("EMAIL_FROM")            # remitente verificado en Brevo (ej. tu gmail)


settings = Settings()
