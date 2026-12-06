"""Correo de confirmación del trato, para el chofer y el cliente.

Usa la API HTTP de Brevo (o Resend): Railway bloquea el envío por SMTP. Sin clave configurada no envía nada.
"""
import html
import logging

import httpx

from app.config import settings

log = logging.getLogger("correo")


def disponible() -> bool:
    return bool((settings.BREVO_API_KEY and settings.EMAIL_FROM) or settings.RESEND_API_KEY)


def _fila(k: str, v) -> str:
    return (f'<tr><td style="padding:6px 12px;color:#5b6b64">{html.escape(k)}</td>'
            f'<td style="padding:6px 12px;font-weight:600">{html.escape(str(v))}</td></tr>')


def comprobante_html(c: dict, para: str, contraparte: list[tuple[str, str]], instruccion: str) -> str:
    filas = "".join(_fila(k, v) for k, v in [
        ("Folio", c["folio"]), ("Emitido", c["emitido"]), ("Carga", c["carga"]), ("Ruta", c["ruta"]),
        ("Retiro", c["retiro"]), ("Tarifa pactada", f"${c['tarifa_pactada']:,}".replace(",", ".")),
        ("Pago", c["plazo_pago"]), ("Espera incluida", c["espera_incluida"]), ("Camión", c["chofer_camion"]),
    ] + contraparte)
    return f"""<div style="font-family:Arial,sans-serif;max-width:560px;margin:auto;color:#13201b">
<div style="background:#0b6e4f;color:#fff;padding:18px 22px;border-radius:12px 12px 0 0">
<b style="font-size:20px">Vuelta Llena</b><br>Confirmación de viaje {html.escape(c['folio'])}</div>
<div style="border:1px solid #dfe7e3;border-top:0;padding:18px 22px;border-radius:0 0 12px 12px">
<p>Hola {html.escape(para)}, este es el registro del trato que cerramos por ti.</p>
<table style="border-collapse:collapse;width:100%;background:#f5f8f6;border-radius:8px">{filas}</table>
<p style="background:#fff4e6;border-left:4px solid #e8590c;padding:10px 12px">{html.escape(instruccion)}</p>
<p style="color:#5b6b64;font-size:12px">Correo automático de Vuelta Llena, el despachador con IA para camioneros.</p>
</div></div>"""


async def enviar(destino: str, asunto: str, cuerpo_html: str) -> bool:
    if not destino or not disponible():
        return False
    try:
        async with httpx.AsyncClient(timeout=20) as c:
            if settings.BREVO_API_KEY and settings.EMAIL_FROM:
                r = await c.post("https://api.brevo.com/v3/smtp/email", headers={"api-key": settings.BREVO_API_KEY},
                                 json={"sender": {"name": "Vuelta Llena", "email": settings.EMAIL_FROM},
                                       "to": [{"email": destino}], "subject": asunto, "htmlContent": cuerpo_html})
            else:
                r = await c.post("https://api.resend.com/emails",
                                 headers={"Authorization": f"Bearer {settings.RESEND_API_KEY}"},
                                 json={"from": settings.EMAIL_FROM or "Vuelta Llena <onboarding@resend.dev>",
                                       "to": [destino], "subject": asunto, "html": cuerpo_html})
        if r.status_code >= 300:
            log.warning("El correo no salió: %s %s", r.status_code, r.text[:200])
            return False
        return True
    except Exception as e:
        log.warning("No se pudo enviar el correo: %s", e)
        return False
