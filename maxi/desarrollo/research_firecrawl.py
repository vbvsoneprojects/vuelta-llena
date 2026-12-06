"""Investigación exhaustiva con Firecrawl (API key desde .env, nunca hardcodeada).

Fase A: búsquedas (cheap) — títulos, URLs, descripciones.
Fase B: scraping de URLs seleccionadas — markdown completo (1 crédito por página).

Uso:
  python maxi/desarrollo/research_firecrawl.py --phase A
  python maxi/desarrollo/research_firecrawl.py --phase B --urls url1 url2 ...
"""
import argparse
import asyncio
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import httpx

ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(ROOT))

from app.config import settings

OUT = Path(__file__).parent / "research" / "raw"
OUT.mkdir(parents=True, exist_ok=True)

EXCLUIR = ["facebook.com", "instagram.com", "whatsapp.com", "x.com", "twitter.com", "tiktok.com",
           "linkedin.com", "indeed.com", "cl.indeed.com", "laborum.cl", "trabajando.cl",
           "computrabajo.com", "chiletrabajos.cl", "bne.cl", "getonbrd.com", "glassdoor.com"]

QUERIES = [
    # Reclamos camioneros -> proveedores
    "camioneros reclamos proveedores Chile pago",
    "camionero no me paga proveedor Chile",
    "camioneros Chile problemas proveedores",
    # Reclamos proveedores -> camioneros
    "proveedor reclama camionero no entregó carga Chile",
    "proveedores reclamos camioneros Chile",
    # Problemáticas de camioneros
    "camioneros independientes Chile problemas pago",
    "camioneros Chile atraso entrega carga",
    "problemas camioneros independientes Chile gremio",
    # Tiempos y respuesta entre actores
    "tiempos respuesta camionero proveedor flete Chile",
    "transporte de carga Chile tiempos entrega",
    # Reclamos SERNAC
    "SERNAC reclamos transporte carga",
    "SERNAC reclamos transporte camioneros",
    # Estadísticas y mercado
    "transporte de carga Chile estadísticas mercado",
    "sector transporte de carga Chile impacto económico",
    "gremios camioneros Chile estadísticas",
    # Marco legal
    "transporte de carga Chile marco legal gremio",
    "Ley del Consumidor transporte carga Chile",
    # Foros y experiencias
    "foro camioneros Chile problemas",
    "camioneros Chile experiencia pago",
    # Carga específica
    "carga Chile pago tarde flete",
    "carga peligrosa Chile transporte camioneros",
    "flete Chile precio 2026",
]


async def search(client: httpx.AsyncClient, q: str, limit: int = 8) -> dict:
    r = await client.post(
        f"{settings.FIRECRAWL_BASE_URL}/v2/search",
        headers={"Authorization": f"Bearer {settings.FIRECRAWL_API_KEY}"},
        json={"query": q, "limit": limit, "country": "CL", "tbs": "qdr:m",
              "excludeDomains": EXCLUIR},
    )
    r.raise_for_status()
    data = r.json()
    web = (data.get("data") or {}).get("web") or []
    return {"query": q, "results": web}


async def scrape(client: httpx.AsyncClient, url: str) -> dict:
    r = await client.post(
        f"{settings.FIRECRAWL_BASE_URL}/v2/scrape",
        headers={"Authorization": f"Bearer {settings.FIRECRAWL_API_KEY}"},
        json={"url": url, "formats": ["markdown"], "onlyMainContent": True},
    )
    r.raise_for_status()
    data = r.json()
    markdown = (data.get("data") or {}).get("markdown") or data.get("markdown") or ""
    return {"url": url, "markdown": markdown}


async def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--phase", choices=["A", "B"], required=True)
    ap.add_argument("--urls", nargs="*", default=[])
    ap.add_argument("--limit", type=int, default=8)
    args = ap.parse_args()

    if not settings.FIRECRAWL_API_KEY:
        print("ERROR: FIRECRAWL_API_KEY no está configurada en .env")
        sys.exit(1)

    async with httpx.AsyncClient(timeout=120) as c:
        if args.phase == "A":
            print(f"Fase A: {len(QUERIES)} búsquedas...")
            resultados = []
            for i, q in enumerate(QUERIES, 1):
                try:
                    res = await search(c, q, args.limit)
                    resultados.append(res)
                    print(f"  [{i}/{len(QUERIES)}] {q}: {len(res['results'])} resultados")
                except Exception as e:
                    print(f"  [{i}/{len(QUERIES)}] {q}: ERROR {e}")
                    resultados.append({"query": q, "results": [], "error": str(e)})
            out = OUT / "searches.json"
            out.write_text(json.dumps(resultados, ensure_ascii=False, indent=2), encoding="utf-8")
            total = sum(len(r["results"]) for r in resultados)
            print(f"\nGuardado: {out}")
            print(f"Total resultados: {total}")
        else:
            if not args.urls:
                print("ERROR: --urls requerido para la fase B")
                sys.exit(1)
            print(f"Fase B: {len(args.urls)} páginas...")
            for i, url in enumerate(args.urls, 1):
                try:
                    res = await scrape(c, url)
                    out = OUT / f"page-{i:02d}.md"
                    out.write_text(res["markdown"], encoding="utf-8")
                    print(f"  [{i}/{len(args.urls)}] {url}: {len(res['markdown'])} chars")
                except Exception as e:
                    print(f"  [{i}/{len(args.urls)}] {url}: ERROR {e}")


if __name__ == "__main__":
    asyncio.run(main())
