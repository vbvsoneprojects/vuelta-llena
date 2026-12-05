"""Prueba de punta a punta contra el servidor corriendo (modo mock)."""
import json, threading, time, sys
import httpx

B = "http://localhost:8000"
ev = []
def escuchar():
    with httpx.stream("GET", B + "/api/eventos", timeout=None) as r:
        for line in r.iter_lines():
            if line.startswith("data: "):
                ev.append(json.loads(line[6:]))
threading.Thread(target=escuchar, daemon=True).start()
time.sleep(1)
httpx.post(B + "/api/simulador/reiniciar")
httpx.post(B + "/api/simulador/velocidad", json={"intervalo": 0.2})
httpx.post(B + "/api/simulador/iniciar")
time.sleep(2)
httpx.post(B + "/api/chofer/texto", json={"texto": "Descargo en Santiago a las 15:00, tengo rampla refrigerada de 24 pallets, quiero volver a San Antonio, mínimo 350 lucas"})
t0 = time.time()
while time.time() - t0 < 60:
    e = httpx.get(B + "/api/estado").json()
    if e["estado"] == "esperando_confirmacion":
        break
    time.sleep(0.5)
print("estado:", e["estado"], "| mensajes:", len(e["mensajes"]), "| cargas:", len(e["cargas"]))
print("top3:", [(m["carga"]["tipo_carga"], m["carga"]["origen"], m["puntaje"]) for m in e["ranking"][:3]])
for l in e["negociacion"]["transcript"]:
    print(f"  {l['rol']:11} {l['texto']}")
print("chofer <-", e["chat_chofer"][-1]["texto"])
httpx.post(B + "/api/chofer/texto", json={"texto": "Sí, dale"})
time.sleep(1)
e = httpx.get(B + "/api/estado").json()
print("estado:", e["estado"], "| contadores:", e["contadores"])
print("chofer <-", e["chat_chofer"][-1]["texto"])
from collections import Counter
print("eventos SSE:", dict(Counter(x["tipo"] for x in ev)))
