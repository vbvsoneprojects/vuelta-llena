"""Cliente LLM compatible con OpenAI (Velum Labs, Mistral, etc.) con salida JSON validada por Pydantic."""
import json
import logging
import re
from typing import Optional, Type, TypeVar

from pydantic import BaseModel, ValidationError

from app.config import settings

log = logging.getLogger("llm")
T = TypeVar("T", bound=BaseModel)
_client = None


def disponible() -> bool:
    return not settings.MOCK_LLM and bool(settings.LLM_API_KEY)


def _cliente():
    global _client
    if _client is None:
        from openai import AsyncOpenAI
        _client = AsyncOpenAI(base_url=settings.LLM_BASE_URL, api_key=settings.LLM_API_KEY, timeout=25)
    return _client


def _json_de(texto: str):
    texto = texto.strip()
    texto = re.sub(r"^```(?:json)?|```$", "", texto, flags=re.M).strip()
    return json.loads(texto)


async def completar_json(system: str, user: str, modelo: Type[T], intentos: int = 2) -> Optional[T]:
    """Pide JSON al LLM y lo valida contra `modelo`. Devuelve None si no se pudo (el llamador usa el respaldo)."""
    if not disponible():
        return None
    schema = json.dumps(modelo.model_json_schema(), ensure_ascii=False)
    mensajes = [
        {"role": "system", "content": f"{system}\n\nResponde SOLO con un objeto JSON válido que cumpla este JSON Schema:\n{schema}"},
        {"role": "user", "content": user},
    ]
    for intento in range(intentos):
        try:
            r = await _cliente().chat.completions.create(
                model=settings.LLM_MODEL, messages=mensajes, temperature=0,
                response_format={"type": "json_object"},
            )
            contenido = r.choices[0].message.content or ""
            return modelo.model_validate(_json_de(contenido))
        except (ValidationError, json.JSONDecodeError) as e:
            log.warning("JSON inválido del LLM (intento %s): %s", intento + 1, e)
            mensajes.append({"role": "user", "content": f"El JSON no era válido: {e}. Corrígelo y responde solo el JSON."})
        except Exception as e:  # red, cuota, modelo inexistente...
            log.warning("Fallo del LLM: %s", e)
            return None
    return None
