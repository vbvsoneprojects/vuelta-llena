"""SQLite mínimo: registro de mensajes, cargas extraídas y viajes confirmados."""
import json
import sqlite3
import time

from app.config import settings

_conn: sqlite3.Connection | None = None


def conn() -> sqlite3.Connection:
    global _conn
    if _conn is None:
        settings.DB_PATH.parent.mkdir(parents=True, exist_ok=True)
        _conn = sqlite3.connect(settings.DB_PATH, check_same_thread=False)
        _conn.executescript("""
            CREATE TABLE IF NOT EXISTS mensajes (id INTEGER, ts REAL, autor TEXT, texto TEXT, tipo TEXT, fuente TEXT);
            CREATE TABLE IF NOT EXISTS cargas (id TEXT, ts REAL, json TEXT);
            CREATE TABLE IF NOT EXISTS viajes (ts REAL, perfil TEXT, carga TEXT, resultado TEXT,
                                               precio_final INTEGER, km_evitados REAL, co2_kg REAL);
            CREATE TABLE IF NOT EXISTS choferes (chat_id TEXT PRIMARY KEY, ts REAL, json TEXT);
            CREATE TABLE IF NOT EXISTS clientes (user_id TEXT PRIMARY KEY, ts REAL, json TEXT);
        """)
        cols = {f[1] for f in _conn.execute("PRAGMA table_info(viajes)").fetchall()}
        for col in ("chofer", "detalle"):            # bases creadas antes de "Mis viajes"
            if col not in cols:
                _conn.execute(f"ALTER TABLE viajes ADD COLUMN {col} TEXT")
        _conn.commit()
    return _conn


def guardar_chofer(chat_id: str, datos: dict) -> None:
    conn().execute("INSERT OR REPLACE INTO choferes VALUES (?,?,?)", (str(chat_id), time.time(), json.dumps(datos)))
    conn().commit()


def chofer(chat_id: str) -> dict | None:
    fila = conn().execute("SELECT json FROM choferes WHERE chat_id = ?", (str(chat_id),)).fetchone()
    return json.loads(fila[0]) if fila else None


def guardar_cliente(user_id: str, datos: dict) -> None:
    conn().execute("INSERT OR REPLACE INTO clientes VALUES (?,?,?)", (str(user_id), time.time(), json.dumps(datos)))
    conn().commit()


def cliente(user_id: str) -> dict | None:
    fila = conn().execute("SELECT json FROM clientes WHERE user_id = ?", (str(user_id),)).fetchone()
    return json.loads(fila[0]) if fila else None


def borrar_registro(tabla: str, clave: str) -> bool:
    """Borra un chofer o un cliente registrado (para que se registre de nuevo)."""
    col = {"choferes": "chat_id", "clientes": "user_id"}[tabla]
    n = conn().execute(f"DELETE FROM {tabla} WHERE {col} = ?", (str(clave),)).rowcount
    conn().commit()
    return n > 0


def clientes() -> list[dict]:
    return [{**json.loads(f[1]), "ts": f[0]} for f in conn().execute("SELECT ts, json FROM clientes ORDER BY ts DESC").fetchall()]


def choferes() -> list[dict]:
    return [{**json.loads(f[1]), "ts": f[0]} for f in conn().execute("SELECT ts, json FROM choferes ORDER BY ts DESC").fetchall()]



def guardar_mensaje(msg, tipo: str, fuente: str) -> None:
    conn().execute("INSERT INTO mensajes VALUES (?,?,?,?,?,?)", (msg.id, time.time(), msg.autor, msg.texto, tipo, fuente))
    conn().commit()


def guardar_carga(carga) -> None:
    conn().execute("INSERT INTO cargas VALUES (?,?,?)", (carga.id, time.time(), carga.model_dump_json()))
    conn().commit()


def guardar_viaje(perfil, carga, resultado, km: float, co2: float, chofer: str | None = None,
                  detalle: dict | None = None) -> None:
    conn().execute("INSERT INTO viajes (ts, perfil, carga, resultado, precio_final, km_evitados, co2_kg, chofer, detalle) "
                   "VALUES (?,?,?,?,?,?,?,?,?)", (
                       time.time(), perfil.model_dump_json(), carga.model_dump_json(), resultado.model_dump_json(),
                       resultado.precio_final, km, co2, str(chofer) if chofer else None, json.dumps(detalle or {})))
    conn().commit()


def viajes_de(chofer: str) -> list[dict]:
    """Viajes cerrados por un chofer, del más nuevo al más antiguo."""
    filas = conn().execute("SELECT ts, carga, precio_final, km_evitados, co2_kg, detalle FROM viajes WHERE chofer = ? "
                           "ORDER BY ts DESC", (str(chofer),)).fetchall()
    return [{"ts": f[0], "carga": json.loads(f[1]), "precio_final": f[2], "km_evitados": f[3], "co2_kg": f[4],
             **json.loads(f[5] or "{}")} for f in filas]


def viajes() -> list[dict]:
    filas = conn().execute("SELECT ts, carga, precio_final, km_evitados, co2_kg FROM viajes ORDER BY ts DESC").fetchall()
    return [{"ts": f[0], "carga": json.loads(f[1]), "precio_final": f[2], "km_evitados": f[3], "co2_kg": f[4]} for f in filas]
