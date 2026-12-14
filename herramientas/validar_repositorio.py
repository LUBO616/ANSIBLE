#!/usr/bin/env python3
"""Verifica estructura, formatos y referencias sin conectar con ningún host."""
from __future__ import annotations

import ast
import json
import re
import sys
from pathlib import Path
from urllib.parse import unquote, urlsplit

import yaml

RAIZ = Path(__file__).resolve().parents[1]
OMITIR = {".git", ".venv", "venv", "__pycache__", ".ansible", ".cache", "salidas"}


class CargadorUnico(yaml.SafeLoader):
    """Rechaza claves repetidas que sobrescribirían valores silenciosamente."""


def mapa_unico(cargador, nodo, profundo=False):
    resultado = {}
    for clave_nodo, valor_nodo in nodo.value:
        clave = cargador.construct_object(clave_nodo, deep=profundo)
        if clave in resultado:
            raise ValueError(f"Clave YAML duplicada: {clave!r}")
        resultado[clave] = cargador.construct_object(valor_nodo, deep=profundo)
    return resultado


CargadorUnico.add_constructor(yaml.resolver.BaseResolver.DEFAULT_MAPPING_TAG, mapa_unico)


def archivos(raiz=RAIZ):
    for ruta in sorted(raiz.rglob("*")):
        if ruta.is_file() and not OMITIR.intersection(ruta.relative_to(raiz).parts):
            yield ruta


def revisar_enlaces(ruta, texto, raiz=RAIZ):
    errores = []
    limpio = re.sub(r"```.*?```", "", texto, flags=re.S)
    for destino in re.findall(r"!?\[[^\]]*\]\(([^\s)]+)(?:\s+[^)]*)?\)", limpio):
        destino = destino.strip("<>")
        partes = urlsplit(destino)
        if partes.scheme or partes.netloc or not partes.path:
            continue
        objetivo = (ruta.parent / unquote(partes.path)).resolve()
        if not objetivo.is_relative_to(raiz.resolve()):
            errores.append(f"Referencia fuera del repositorio: {destino}")
        elif not objetivo.exists():
            errores.append(f"Referencia inexistente: {destino}")
    return errores


def validar(raiz=RAIZ):
    errores = []
    cuentas = {"yaml": 0, "json": 0, "python": 0, "markdown": 0}
    claves_privadas = re.compile(r"-----BEGIN (?:OPENSSH |RSA |EC |DSA )?PRIVATE KEY-----\s*\n")
    token_literal = re.compile(r"(?:hvs\.|github_pat_)[A-Za-z0-9_]{25,}")
    for ruta in archivos(raiz):
        ext = ruta.suffix.lower()
        if ext not in {".yml", ".yaml", ".json", ".py", ".md", ".cfg", ".hcl", ".env", ".example"}:
            continue
        relativo = ruta.relative_to(raiz)
        try:
            texto = ruta.read_text(encoding="utf-8")
            if claves_privadas.search(texto) or token_literal.search(texto):
                errores.append(f"{relativo}: posible credencial literal")
            if ext in {".yml", ".yaml"}:
                list(yaml.load_all(texto, Loader=CargadorUnico))
                cuentas["yaml"] += 1
            elif ext == ".json":
                json.loads(texto)
                cuentas["json"] += 1
            elif ext == ".py":
                ast.parse(texto, filename=str(relativo))
                cuentas["python"] += 1
            elif ext == ".md":
                cuentas["markdown"] += 1
                errores.extend(f"{relativo}: {e}" for e in revisar_enlaces(ruta, texto, raiz))
        except (ValueError, SyntaxError, yaml.YAMLError, UnicodeError) as exc:
            errores.append(f"{relativo}: {exc}")
    try:
        catalogo = json.loads((raiz / "catalogo.json").read_text())
        proyectos = catalogo["proyectos"]
        ids = [p["id"] for p in proyectos]
        if ids != [f"P{i:03d}" for i in range(1, 21)]:
            errores.append("Catálogo: se requieren P001–P020, únicos y ordenados")
        for proyecto in proyectos:
            carpeta = raiz / proyecto["ruta"]
            if not (carpeta / "README.md").is_file():
                errores.append(f"{proyecto['id']}: falta README")
            if not any(carpeta.rglob("*.yml")) and not any(carpeta.rglob("*.py")):
                errores.append(f"{proyecto['id']}: falta una implementación")
    except (OSError, ValueError, KeyError, TypeError) as exc:
        errores.append(f"Catálogo inválido: {exc}")
    return cuentas, errores


def main():
    cuentas, errores = validar()
    print(json.dumps({"archivos_verificados": cuentas, "errores": len(errores)}, ensure_ascii=False))
    for error in errores:
        print(error, file=sys.stderr)
    return 1 if errores else 0


if __name__ == "__main__":
    sys.exit(main())
