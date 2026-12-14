#!/usr/bin/env python3
"""Respaldo verificable de archivos regulares; nunca elimina copias."""
import argparse
from datetime import datetime, timezone
import hashlib
import io
import json
import os
from pathlib import Path, PurePosixPath
import stat
import tarfile
import tempfile
import time
import uuid

MAX_ARCHIVOS = 100000
MAX_BYTES = 64 * 1024**3
PROHIBIDOS = (Path("/proc"), Path("/sys"), Path("/dev"), Path("/run"))
def sha256(ruta):
    h = hashlib.sha256()
    with Path(ruta).open("rb") as f:
        for bloque in iter(lambda: f.read(1024 * 1024), b""):
            h.update(bloque)
    return h.hexdigest()

def ruta_real(ruta):
    p = Path(ruta)
    if not p.is_absolute() or ".." in p.parts:
        raise ValueError("La ruta debe ser absoluta y no contener '..'.")
    if p.resolve() != p:
        raise ValueError("Se rechazan rutas con enlaces simbolicos.")
    return p

def listar(origenes, destino):
    destino = ruta_real(destino)
    archivos = {}
    for texto in origenes:
        origen = ruta_real(texto)
        if origen == Path("/") or any(origen == p or p in origen.parents for p in PROHIBIDOS):
            raise ValueError("Origen demasiado amplio o sistema virtual.")
        if origen == destino or origen in destino.parents:
            raise ValueError("El destino no puede estar dentro del origen.")
        if not origen.exists():
            raise ValueError("Un origen no existe.")
        candidatos = [origen] if origen.is_file() else sorted(origen.rglob("*"))
        for p in candidatos:
            modo = p.lstat().st_mode
            if stat.S_ISLNK(modo):
                raise ValueError("El origen contiene enlaces simbolicos.")
            if stat.S_ISDIR(modo):
                continue
            if not stat.S_ISREG(modo):
                raise ValueError("Solo se admiten archivos regulares.")
            archivos[str(p)] = p
    ordenados = sorted(archivos.values())
    total = sum(p.stat().st_size for p in ordenados)
    if len(ordenados) > MAX_ARCHIVOS or total > MAX_BYTES:
        raise ValueError("Se supera el limite del respaldo de laboratorio.")
    return ordenados, total

class LectorHash:
    def __init__(self, archivo):
        self.archivo = archivo
        self.hash = hashlib.sha256()
    def read(self, cantidad=-1):
        datos = self.archivo.read(cantidad)
        self.hash.update(datos)
        return datos

def crear(origenes, destino, autorizar=False):
    if autorizar is not True:
        raise ValueError("La creacion requiere --autorizar-cambios.")
    archivos, total = listar(origenes, destino)
    destino = ruta_real(destino)
    destino.mkdir(parents=True, exist_ok=True, mode=0o700)
    if destino.stat().st_mode & 0o077:
        raise ValueError("El directorio destino debe tener permisos 0700.")
    nombre = "p014-" + datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ") + "-" + uuid.uuid4().hex[:8] + ".tar.gz"
    salida = destino / nombre
    manifiesto = {"esquema": 1, "creado_utc": datetime.now(timezone.utc).isoformat(),
                  "origenes": [str(p) for p in origenes], "archivos": []}
    fd, temporal = tempfile.mkstemp(prefix=".p014-", dir=destino)
    os.close(fd)
    try:
        with tarfile.open(temporal, "w:gz") as tar:
            for p in archivos:
                inicial = p.stat()
                ruta = "datos/" + p.as_posix().lstrip("/")
                info = tarfile.TarInfo(ruta)
                info.size = inicial.st_size
                info.mode = stat.S_IMODE(inicial.st_mode) & 0o777
                info.mtime = int(inicial.st_mtime)
                with p.open("rb") as f:
                    lector = LectorHash(f)
                    tar.addfile(info, lector)
                final = p.stat()
                if (inicial.st_size, inicial.st_mtime_ns, inicial.st_ino) != (final.st_size, final.st_mtime_ns, final.st_ino):
                    raise ValueError("Un archivo cambio durante el respaldo; detener escrituras y reintentar.")
                manifiesto["archivos"].append({"ruta": ruta, "size": info.size,
                    "sha256": lector.hash.hexdigest(), "modo": oct(info.mode)})
            datos = json.dumps(manifiesto, sort_keys=True, ensure_ascii=False).encode()
            info = tarfile.TarInfo("MANIFIESTO.json")
            info.mode = 0o600
            info.size = len(datos)
            tar.addfile(info, io.BytesIO(datos))
        os.rename(temporal, salida)
        suma = sha256(salida)
        with (destino / (nombre + ".sha256")).open("x") as f:
            os.chmod(f.name, 0o600)
            f.write(suma + "\n")
        return {"archivo": str(salida), "sha256": suma, "archivos": len(archivos), "bytes": total}
    except BaseException:
        Path(temporal).unlink(missing_ok=True)
        salida.unlink(missing_ok=True)
        (destino / (nombre + ".sha256")).unlink(missing_ok=True)
        raise

def verificar(archivo):
    archivo = ruta_real(archivo)
    esperado = Path(str(archivo) + ".sha256").read_text().strip()
    if len(esperado) != 64 or sha256(archivo) != esperado:
        raise ValueError("La suma SHA256 del archivo no coincide.")
    with tarfile.open(archivo, "r:gz") as tar:
        miembros = tar.getmembers()
        if len(miembros) > MAX_ARCHIVOS + 1 or sum(m.size for m in miembros) > MAX_BYTES + 16 * 1024**2:
            raise ValueError("Archivo de respaldo fuera de limites.")
        nombres = [m.name for m in miembros]
        if len(nombres) != len(set(nombres)):
            raise ValueError("Entradas duplicadas.")
        for m in miembros:
            p = PurePosixPath(m.name)
            if not m.isfile() or p.is_absolute() or ".." in p.parts:
                raise ValueError("Entrada insegura en el respaldo.")
        meta = tar.getmember("MANIFIESTO.json")
        if meta.size > 16 * 1024**2:
            raise ValueError("Manifiesto demasiado grande.")
        manifiesto = json.load(tar.extractfile(meta))
        if manifiesto.get("esquema") != 1 or not isinstance(manifiesto.get("archivos"), list):
            raise ValueError("Manifiesto incompatible.")
        registros = manifiesto["archivos"]
        rutas = [r["ruta"] for r in registros]
        if len(rutas) != len(set(rutas)) or set(rutas) | {"MANIFIESTO.json"} != set(nombres):
            raise ValueError("El manifiesto no corresponde al contenido.")
        for r in registros:
            if not r["ruta"].startswith("datos/"):
                raise ValueError("Ruta de datos invalida.")
            m = tar.getmember(r["ruta"])
            h = hashlib.sha256()
            with tar.extractfile(m) as f:
                for bloque in iter(lambda: f.read(1024 * 1024), b""):
                    h.update(bloque)
            if m.size != r["size"] or h.hexdigest() != r["sha256"]:
                raise ValueError("Un archivo no corresponde al manifiesto.")
    return manifiesto

def recuperar(archivo, destino, autorizar=False):
    if autorizar is not True:
        raise ValueError("La recuperacion requiere --autorizar-cambios.")
    manifiesto = verificar(archivo)
    destino = ruta_real(destino)
    if destino.exists():
        raise ValueError("La recuperacion exige un directorio nuevo.")
    destino.mkdir(mode=0o700, parents=False)
    with tarfile.open(archivo, "r:gz") as tar:
        for r in manifiesto["archivos"]:
            relativo = PurePosixPath(r["ruta"]).relative_to("datos")
            salida = destino.joinpath(*relativo.parts)
            salida.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
            miembro = tar.getmember(r["ruta"])
            if not miembro.isfile() or miembro.size != r["size"]:
                raise ValueError("La copia cambio despues de la verificacion.")
            h = hashlib.sha256()
            cantidad = 0
            with tar.extractfile(miembro) as origen, salida.open("xb") as f:
                os.chmod(salida, 0o600)
                for bloque in iter(lambda: origen.read(1024 * 1024), b""):
                    cantidad += len(bloque)
                    if cantidad > r["size"]:
                        raise ValueError("El contenido extraido excede el tamano aprobado.")
                    h.update(bloque)
                    f.write(bloque)
            if cantidad != r["size"] or h.hexdigest() != r["sha256"]:
                salida.unlink()
                raise ValueError("El contenido extraido no coincide con el manifiesto verificado.")
    return {"directorio": str(destino), "archivos": len(manifiesto["archivos"])}

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="operacion", required=True)
    for nombre in ("plan", "crear"):
        p = sub.add_parser(nombre)
        p.add_argument("--origen", action="append", required=True)
        p.add_argument("--destino", required=True)
        p.add_argument("--autorizar-cambios", action="store_true")
    p = sub.add_parser("verificar")
    p.add_argument("--archivo", required=True)
    p = sub.add_parser("recuperar")
    p.add_argument("--archivo", required=True)
    p.add_argument("--destino", required=True)
    p.add_argument("--autorizar-cambios", action="store_true")
    p = sub.add_parser("retencion")
    p.add_argument("--destino", required=True)
    p.add_argument("--dias", type=int, default=30)
    args = parser.parse_args()
    if args.operacion == "plan":
        archivos, total = listar(args.origen, args.destino)
        resultado = {"archivos": len(archivos), "bytes": total, "destino": args.destino}
    elif args.operacion == "crear":
        resultado = crear(args.origen, args.destino, args.autorizar_cambios)
    elif args.operacion == "verificar":
        m = verificar(args.archivo)
        resultado = {"verificado": True, "archivos": len(m["archivos"])}
    elif args.operacion == "recuperar":
        resultado = recuperar(args.archivo, args.destino, args.autorizar_cambios)
    else:
        if args.dias < 1:
            raise ValueError("La retencion debe ser positiva.")
        corte = time.time() - args.dias * 86400
        resultado = {"solo_informe": True, "copias_antiguas": [
            str(p) for p in sorted(ruta_real(args.destino).glob("p014-*.tar.gz"))
            if p.stat().st_mtime < corte]}
    print(json.dumps(resultado, ensure_ascii=False))
if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, KeyError, tarfile.TarError) as exc:
        raise SystemExit("ERROR: " + str(exc))
