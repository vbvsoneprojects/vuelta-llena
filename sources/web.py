"""Fuente 2: avisos de carga publicados en la web abierta (Firecrawl Search + Scrape).

Para el viaje del chofer arma búsquedas como "se necesita camión Santiago San Antonio", trae las páginas
de las últimas 24 h en markdown, las corta en párrafos y cada párrafo pasa por el MISMO extractor del grupo.
Solo páginas públicas: se excluyen redes sociales y sitios que exigen sesión (sus términos lo prohíben).

Docs: https://docs.firecrawl.dev/api-reference/endpoint/search  (POST /v2/search, Bearer fc-...)
Costo aprox.: 2 créditos por cada 10 resultados + 1 crédito por página extraída.
"""
import json
import logging
import re
from pathlib import Path
from urllib.parse import urlparse

import httpx

from app.config import settings
from app.models import Mensaje, PerfilViaje

log = logging.getLogger("web")
ultimo = {"consultas": 0, "paginas": 0, "candidatos": 0, "fuente": "simulado"}   # resumen de la última búsqueda
EXCLUIR = ["facebook.com", "instagram.com", "whatsapp.com", "x.com", "twitter.com", "tiktok.com", "linkedin.com",
           # portales de empleo: hablan de "carga y descarga" pero son ofertas de trabajo, no fletes
           "indeed.com", "cl.indeed.com", "laborum.cl", "trabajando.cl", "computrabajo.com", "chiletrabajos.cl",
           "bne.cl", "getonbrd.com", "glassdoor.com"]
RUIDO = re.compile(r"https?://|empleo|contrato|renta|postula|operario|ayudante|vacante|sueldo|currículum|curriculum", re.I)
SEMILLA = Path(__file__).with_name("web_simulada.json")
SENALES = re.compile(r"camion|camión|flete|carga|pallet|ton|rampla|reefer|lucas|\$\s?\d", re.I)


def disponible() -> bool:
    return not settings.MOCK_SCRAPING and bool(settings.FIRECRAWL_API_KEY)


def consultas(p: PerfilViaje) -> list[str]:
    return [f'"se necesita camión" {p.origen} {p.destino}',
            f'"busco flete" {p.origen} {p.destino} pallets',
            f'carga disponible {p.origen} a {p.destino} camión retorno']


def _parrafos(markdown: str) -> list[str]:
    """Corta la página en párrafos cortos que parezcan aviso de carga."""
    bloques = re.split(r"\n\s*\n|\n[-*] ", markdown or "")
    limpios = [re.sub(r"\s+", " ", re.sub(r"[#*_>\[\]()]", " ", b)).strip() for b in bloques]
    return [b for b in limpios if 25 <= len(b) <= 400 and len(SENALES.findall(b)) >= 2 and not RUIDO.search(b)][:15]


async def buscar(perfil: PerfilViaje, desde_id: int = 20_000) -> list[Mensaje]:
    """Devuelve avisos encontrados como Mensaje (autor = dominio, fuente = 'web')."""
    if not disponible():
        datos = json.loads(SEMILLA.read_text(encoding="utf-8"))
        ultimo.update(consultas=0, paginas=len(datos), candidatos=len(datos), fuente="simulado")
        return [Mensaje(id=desde_id + i, **d) for i, d in enumerate(datos)]

    mensajes: list[Mensaje] = []
    vistos: set[str] = set()
    async with httpx.AsyncClient(timeout=90) as c:
        for q in consultas(perfil):
            try:
                r = await c.post(f"{settings.FIRECRAWL_BASE_URL}/v2/search",
                                 headers={"Authorization": f"Bearer {settings.FIRECRAWL_API_KEY}"},
                                 json={"query": q, "limit": 5, "country": "CL", "tbs": "qdr:w",
                                       "excludeDomains": EXCLUIR,
                                       "scrapeOptions": {"formats": ["markdown"], "onlyMainContent": True}})
                r.raise_for_status()
                resultados = (r.json().get("data") or {}).get("web") or []
            except Exception as e:
                log.warning("Firecrawl falló para %r: %s", q, e)
                continue
            for res in resultados:
                url = res.get("url") or ""
                if url in vistos:
                    continue
                vistos.add(url)
                dominio = urlparse(url).netloc.replace("www.", "")
                for texto in _parrafos(res.get("markdown") or res.get("description") or ""):
                    mensajes.append(Mensaje(id=desde_id + len(mensajes), autor=dominio, texto=texto,
                                            hora="web", fuente="web", url=url))
    ultimo.update(consultas=len(consultas(perfil)), paginas=len(vistos), candidatos=len(mensajes), fuente="Firecrawl")
    log.info("Web: %s páginas, %s avisos candidatos", len(vistos), len(mensajes))
    return mensajes[:40]
