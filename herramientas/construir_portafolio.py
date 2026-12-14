#!/usr/bin/env python3
"""Construye vistas HTML locales de documentos y código, sin dependencias web."""
from __future__ import annotations

import html
import json
import os
from pathlib import Path
import re
import shutil
from urllib.parse import unquote, urlsplit

import markdown

RAIZ = Path(__file__).resolve().parents[1]
PORTAL = RAIZ / "portafolio"
OMITIR = {".git", ".venv", "venv", "__pycache__", ".ansible", ".cache", "salidas", "portafolio"}
EXTENSIONES = {".md", ".yml", ".yaml", ".json", ".py", ".sh", ".hcl", ".j2", ".cfg", ".txt", ".container", ".service", ".example"}


def relativo(destino, origen):
    return Path(os.path.relpath(destino, origen.parent)).as_posix()


def construir():
    vistas = PORTAL / "vistas"
    if vistas.exists():
        shutil.rmtree(vistas)
    vistas.mkdir()
    medios = PORTAL / "medios"
    if medios.exists():
        shutil.rmtree(medios)
    shutil.copytree(RAIZ / "recursos", medios, dirs_exist_ok=True)
    catalogo = json.loads((RAIZ / "catalogo.json").read_text())
    (PORTAL / "activos/catalogo.js").write_text(
        '"use strict";\nwindow.CATALOGO = ' + json.dumps(catalogo, ensure_ascii=False, indent=2) + ';\n'
    )
    fuentes = []
    for ruta in sorted(RAIZ.rglob("*")):
        if not ruta.is_file() or OMITIR.intersection(ruta.relative_to(RAIZ).parts):
            continue
        if ruta.suffix in EXTENSIONES or ruta.name == "LICENSE":
            fuentes.append(ruta)
    salidas = {ruta: vistas / (str(ruta.relative_to(RAIZ)) + ".html") for ruta in fuentes}
    for fuente, salida in salidas.items():
        texto = fuente.read_text(encoding="utf-8")
        es_markdown = fuente.suffix == ".md"
        if es_markdown:
            # En la vista de lectura se utiliza la portada estática.
            texto = texto.replace("recursos/animaciones/portada.gif", "recursos/imagenes/portada.png")
            if fuente.name in {"README.md", "README-sin-animacion.md"} and fuente.parent == RAIZ:
                texto = texto.replace('<div align="center">', '').replace('</div>', '')
            cuerpo = markdown.markdown(texto, extensions=["fenced_code", "tables", "toc", "sane_lists"])
            if fuente in {RAIZ / "README.md", RAIZ / "README-sin-animacion.md", RAIZ / "docs/arquitectura/laboratorio.md"}:
                diagrama = relativo(medios / "imagenes/arquitectura.svg", salida)
                cuerpo = re.sub(r'<pre><code class="language-mermaid">.*?</code></pre>',
                                f'<img src="{diagrama}" alt="Arquitectura DEV a QA">', cuerpo, flags=re.S)
            if fuente == RAIZ / "proyectos/p003-parcheo-seguridad/README.md":
                diagrama = relativo(medios / "imagenes/p003-flujo.svg", salida)
                cuerpo = re.sub(r'<pre><code class="language-mermaid">.*?</code></pre>',
                                f'<img src="{diagrama}" alt="Flujo P003 con aprobación y recuperación">', cuerpo, flags=re.S)
        else:
            cuerpo = f'<h1>{html.escape(fuente.name)}</h1><pre class="codigo-fuente"><code>{html.escape(texto)}</code></pre>'

        def reescribir(coincidencia):
            atributo, comilla, destino = coincidencia.group(1, 2, 3)
            partes = urlsplit(html.unescape(destino))
            if partes.scheme or partes.netloc or not partes.path:
                return coincidencia.group(0)
            objetivo = (fuente.parent / unquote(partes.path)).resolve()
            if objetivo.is_dir() and (objetivo / "README.md").is_file():
                objetivo = objetivo / "README.md"
            if objetivo in salidas:
                nuevo = relativo(salidas[objetivo], salida)
            elif objetivo.is_relative_to(RAIZ / "recursos"):
                nuevo = relativo(medios / objetivo.relative_to(RAIZ / "recursos"), salida)
            elif objetivo == PORTAL / "index.html":
                nuevo = relativo(objetivo, salida)
            else:
                return coincidencia.group(0)
            if partes.fragment:
                nuevo += "#" + partes.fragment
            return f'{atributo}={comilla}{html.escape(nuevo, quote=True)}{comilla}'

        if es_markdown:
            cuerpo = re.sub(r'(href|src)=([\"\'])(.*?)\2', reescribir, cuerpo)
        ruta_fuente = fuente.relative_to(RAIZ).as_posix()
        titulo = re.search(r"^#\s+(.+)$", texto, re.M)
        titulo = titulo.group(1) if titulo and es_markdown else fuente.name
        enlaces = (
            relativo(PORTAL / "index.html", salida),
            relativo(PORTAL / "activos/estilo.css", salida),
            relativo(PORTAL / "activos/favicon.svg", salida),
        )
        indice, estilo, favicon = map(lambda s: html.escape(s, quote=True), enlaces)
        etiqueta = "DOCUMENTACIÓN" if es_markdown else "CÓDIGO DE REFERENCIA"
        documento = f'''<!doctype html>
<html lang="es"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{html.escape(titulo)} · ANSIBLE LAB</title><link rel="icon" href="{favicon}" type="image/svg+xml"><link rel="stylesheet" href="{estilo}"></head><body>
<header class="cabecera"><a class="marca" href="{indice}"><img src="{favicon}" width="32" height="32" alt=""><span>ANSIBLE / LAB</span></a><nav aria-label="Documentación"><a href="{indice}#proyectos">Proyectos</a><a href="{indice}#laboratorio">Laboratorio</a></nav></header>
<main class="documento"><p class="migas"><a href="{indice}">LUBO616</a> / {html.escape(ruta_fuente)}</p><div class="informe-proyecto"><span>{etiqueta}</span><span>EDICIÓN 2026.12</span></div><article class="lectura">{cuerpo}</article></main>
<footer class="pie contenedor"><strong>Ángel Lubo · LUBO616</strong><a href="{indice}">Volver al portafolio ↑</a><small>Automatización con control</small></footer></body></html>\n'''
        salida.parent.mkdir(parents=True, exist_ok=True)
        salida.write_text(documento, encoding="utf-8")
    print(f"Portal construido: {len(salidas)} vistas de documentos y código")


if __name__ == "__main__":
    construir()
