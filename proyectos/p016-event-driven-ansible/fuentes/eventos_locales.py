"""Fuente EDA local con HMAC, caducidad y deduplicacion persistente."""
import asyncio
import hashlib
import hmac
import json
import os
from pathlib import Path
import sqlite3
import time
import uuid

def clave_entorno():
    try:
        clave = bytes.fromhex(os.environ.get("EVENTOS_HMAC_KEY", ""))
    except ValueError as exc:
        raise ValueError("EVENTOS_HMAC_KEY debe ser hexadecimal.") from exc
    if len(clave) < 32:
        raise ValueError("Se requiere una clave HMAC de al menos 32 bytes.")
    return clave

def canonico(evento):
    return json.dumps(evento, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()

def firmar(evento, clave):
    return {"evento": evento, "firma": hmac.new(clave, canonico(evento), hashlib.sha256).hexdigest()}

def validar(sobre, clave, ahora=None):
    ahora = int(time.time()) if ahora is None else ahora
    if not isinstance(sobre, dict) or set(sobre) != {"evento", "firma"}:
        raise ValueError("Sobre incompatible.")
    e = sobre["evento"]
    if not isinstance(e, dict) or set(e) != {"id", "instante", "tipo", "entorno", "servicio"}:
        raise ValueError("Campos del evento incompatibles.")
    if not isinstance(sobre["firma"], str) or not hmac.compare_digest(firmar(e, clave)["firma"], sobre["firma"]):
        raise ValueError("Firma invalida.")
    if str(uuid.UUID(e["id"])) != e["id"]:
        raise ValueError("Identificador no canonico.")
    if type(e["instante"]) is not int or not -30 <= ahora - e["instante"] <= 300:
        raise ValueError("Evento vencido o adelantado.")
    if (e["tipo"], e["entorno"], e["servicio"]) != ("servicio_inactivo", "dev", "lab-web.service"):
        raise ValueError("Evento fuera del alcance permitido.")
    return e

def abrir_estado(ruta):
    p = Path(ruta)
    if not p.is_absolute() or p.resolve() != p or not p.parent.is_dir():
        raise ValueError("Estado requiere una ruta absoluta y padre existente sin enlaces.")
    if p.parent.stat().st_mode & 0o077:
        raise ValueError("El directorio de estado debe ser privado (0700).")
    if not p.exists():
        fd = os.open(p, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
        os.close(fd)
    if p.stat().st_mode & 0o077:
        raise ValueError("El archivo de estado debe ser privado (0600).")
    db = sqlite3.connect(p)
    db.execute("CREATE TABLE IF NOT EXISTS eventos (id TEXT PRIMARY KEY, instante INTEGER NOT NULL)")
    return db

def aceptar(db, evento):
    with db:
        cursor = db.execute("INSERT OR IGNORE INTO eventos VALUES (?, ?)", (evento["id"], evento["instante"]))
        return cursor.rowcount == 1

async def main(queue: asyncio.Queue, args: dict):
    archivo = Path(args["archivo"])
    if not archivo.is_absolute() or archivo.resolve() != archivo or not archivo.is_file():
        raise ValueError("Archivo de eventos invalido.")
    if archivo.stat().st_mode & 0o077 or archivo.stat().st_size > 1024 * 1024:
        raise ValueError("El archivo debe ser privado y menor que 1 MiB.")
    clave = clave_entorno()
    db = abrir_estado(args["estado"])
    try:
        with archivo.open() as entrada:
            for numero, linea in enumerate(entrada, 1):
                if numero > 100 or len(linea) > 8192:
                    raise ValueError("Limite de eventos excedido.")
                evento = validar(json.loads(linea), clave)
                if aceptar(db, evento):
                    await queue.put(evento)
                    await asyncio.sleep(0)
    finally:
        db.close()
