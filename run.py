"""Arranca todo: python run.py  ->  http://localhost:8000"""
import threading
import webbrowser

import uvicorn

from app.config import settings

if __name__ == "__main__":
    base = f"http://localhost:{settings.PORT}"
    url = f"{base}/whatsapp"
    print(f"\n  Vuelta Llena -> {url}   (proveedor: {base}/proveedor · dashboard v1: {base}/)")
    print(f"  Webhook de WhatsApp (Twilio): <PUBLIC_BASE_URL>/whatsapp/webhook")
    print(f"  MOCK_LLM={settings.MOCK_LLM}  MOCK_VOICE={settings.MOCK_VOICE}  MOCK_CALLS={settings.MOCK_CALLS}\n")
    threading.Timer(1.5, lambda: webbrowser.open(url)).start()
    uvicorn.run("app.main:app", host="0.0.0.0", port=settings.PORT, log_level="warning")
