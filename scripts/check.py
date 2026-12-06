"""Revisa en vivo cada servicio configurado en .env. Uso: python scripts/check.py
No imprime claves. Gasta muy pocos créditos (1 Croma, 2 Firecrawl, 1 llamada corta al LLM)."""
import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import httpx  # noqa: E402

from app.config import settings as s  # noqa: E402


def linea(nombre, ok, detalle):
    print(f"{'OK  ' if ok else 'FALTA' if ok is None else 'ERROR'} {nombre:10} {detalle}")


async def main():
    async with httpx.AsyncClient(timeout=40) as c:
        # Croma
        if not s.CROMA_API_KEY:
            linea("Croma", None, "pega CROMA_API_KEY en .env")
        else:
            try:
                r = await c.post(f"{s.CROMA_BASE_URL}/cl/pjud/civil-court-rulings-search/v1",
                                 headers={"Authorization": f"Bearer {s.CROMA_API_KEY}"},
                                 json={"query": "Transportes SpA", "per_page": 1})
                linea("Croma", r.status_code == 200, f"HTTP {r.status_code}" + ("" if s.MOCK_CROMA is False else " · falta MOCK_CROMA=false"))
            except Exception as e:
                linea("Croma", False, str(e))
        # LLM
        if not s.LLM_API_KEY:
            linea("LLM", None, "pega LLM_API_KEY (rk_live_...) en .env")
        else:
            try:
                r = await c.post(f"{s.LLM_BASE_URL.rstrip('/')}/chat/completions",
                                 headers={"Authorization": f"Bearer {s.LLM_API_KEY}"},
                                 json={"model": s.LLM_MODEL, "messages": [{"role": "user", "content": "Responde solo: OK"}], "max_tokens": 400})
                linea("LLM", r.status_code == 200, f"HTTP {r.status_code} {s.LLM_MODEL}" + ("" if s.MOCK_LLM is False else " · falta MOCK_LLM=false"))
            except Exception as e:
                linea("LLM", False, str(e))
        # Firecrawl
        if not s.FIRECRAWL_API_KEY:
            linea("Firecrawl", None, "pega FIRECRAWL_API_KEY (fc-...) en .env")
        else:
            try:
                r = await c.post(f"{s.FIRECRAWL_BASE_URL}/v2/search", headers={"Authorization": f"Bearer {s.FIRECRAWL_API_KEY}"},
                                 json={"query": "flete Santiago San Antonio", "limit": 1, "country": "CL"})
                linea("Firecrawl", r.status_code == 200, f"HTTP {r.status_code}" + ("" if s.MOCK_SCRAPING is False else " · falta MOCK_SCRAPING=false"))
            except Exception as e:
                linea("Firecrawl", False, str(e))
        # Twilio
        if not (s.TWILIO_ACCOUNT_SID and s.TWILIO_AUTH_TOKEN):
            linea("Twilio", None, "pega TWILIO_ACCOUNT_SID y TWILIO_AUTH_TOKEN en .env")
        else:
            try:
                r = await c.get(f"https://api.twilio.com/2010-04-01/Accounts/{s.TWILIO_ACCOUNT_SID}.json",
                                auth=(s.TWILIO_ACCOUNT_SID, s.TWILIO_AUTH_TOKEN))
                linea("Twilio", r.status_code == 200, f"HTTP {r.status_code}" + ("" if s.PUBLIC_BASE_URL else " · falta PUBLIC_BASE_URL"))
            except Exception as e:
                linea("Twilio", False, str(e))


asyncio.run(main())
