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
    texto = re.sub(r"<think>.*?</think>", "", texto or "", flags=re.S).strip()   # modelos con razonamiento
    texto = re.sub(r"^```(?:json)?|```$", "", texto, flags=re.M).strip()
    inicio, fin = texto.find("{"), texto.rfind("}")
    if inicio >= 0 and fin > inicio:
        texto = texto[inicio:fin + 1]
    return json.loads(texto)


_usa_response_format = True   # algunos proveedores no aceptan response_format; se desactiva al primer rechazo


async def completar_json(system: str, user: str, modelo: Type[T], intentos: int = 2) -> Optional[T]:
    """Pide JSON al LLM y lo valida contra `modelo`. Devuelve None si no se pudo (el llamador usa el respaldo)."""
    if not disponible():
        return None
    schema = json.dumps(modelo.model_json_schema(), ensure_ascii=False)
    mensajes = [
        {"role": "system", "content": f"{system}\n\nResponde SOLO con un objeto JSON válido que cumpla este JSON Schema:\n{schema}"},
        {"role": "user", "content": user},
    ]
    global _usa_response_format
    for intento in range(intentos):
        try:
            extra = {"response_format": {"type": "json_object"}} if _usa_response_format else {}
            try:
                r = await _cliente().chat.completions.create(
                    model=settings.LLM_MODEL, messages=mensajes, temperature=0, **extra)
            except Exception as e:
                if not extra or "400" not in str(e) and "response_format" not in str(e):
                    raise
                log.info("El proveedor no acepta response_format; sigo sin él")
                _usa_response_format = False
                r = await _cliente().chat.completions.create(
                    model=settings.LLM_MODEL, messages=mensajes, temperature=0)
            contenido = r.choices[0].message.content or ""
            return modelo.model_validate(_json_de(contenido))
        except (ValidationError, json.JSONDecodeError) as e:
            log.warning("JSON inválido del LLM (intento %s): %s", intento + 1, e)
            mensajes.append({"role": "user", "content": f"El JSON no era válido: {e}. Corrígelo y responde solo el JSON."})
        except Exception as e:  # red, cuota, modelo inexistente...
            log.warning("Fallo del LLM: %s", e)
            return None
    return None
