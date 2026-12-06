"""Arranca todo: python run.py  ->  http://localhost:8000"""
import threading
import webbrowser

import uvicorn

from app.config import settings

if __name__ == "__main__":
    base = f"http://localhost:{settings.PORT}"
    url = base
    print(f"\n  Vuelta Llena -> {url}   (landing: {base}/landing)")
    print(f"  MOCK_LLM={settings.MOCK_LLM}  MOCK_VOICE={settings.MOCK_VOICE}  MOCK_CALLS={settings.MOCK_CALLS}\n")
    threading.Timer(1.5, lambda: webbrowser.open(url)).start()
    uvicorn.run("app.main:app", host="0.0.0.0", port=settings.PORT, log_level="warning")
