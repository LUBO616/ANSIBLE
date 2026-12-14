#!/usr/bin/env python3
"""Revisa recursos y enlaces internos del portal estático, sin acceso de red."""
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlsplit
import sys

PORTAL = Path(__file__).resolve().parents[1] / "portafolio"


class Referencias(HTMLParser):
    def __init__(self):
        super().__init__()
        self.enlaces = []
        self.ids = set()

    def handle_starttag(self, tag, attrs):
        valores = dict(attrs)
        if valores.get("id"):
            self.ids.add(valores["id"])
        if tag in {"a", "link"} and valores.get("href"):
            self.enlaces.append(valores["href"])
        if tag in {"img", "script", "source"} and valores.get("src"):
            self.enlaces.append(valores["src"])


def verificar():
    paginas = {}
    for ruta in PORTAL.rglob("*.html"):
        parser = Referencias()
        parser.feed(ruta.read_text(encoding="utf-8"))
        paginas[ruta.resolve()] = parser
    fallos = []
    total = 0
    for ruta, parser in paginas.items():
        for enlace in parser.enlaces:
            partes = urlsplit(enlace)
            if partes.scheme or partes.netloc:
                continue
            total += 1
            destino = (ruta.parent / unquote(partes.path)).resolve() if partes.path else ruta
            if destino.is_dir():
                destino /= "index.html"
            if not destino.is_relative_to(PORTAL.resolve()):
                fallos.append(f"{ruta.relative_to(PORTAL)}: fuera del portal: {enlace}")
            elif not destino.is_file():
                fallos.append(f"{ruta.relative_to(PORTAL)}: no existe: {enlace}")
            elif partes.fragment and destino in paginas and unquote(partes.fragment) not in paginas[destino].ids:
                fallos.append(f"{ruta.relative_to(PORTAL)}: ancla inexistente: {enlace}")
    print(f"Portal: {len(paginas)} páginas, {total} referencias locales, {len(fallos)} fallos")
    for fallo in fallos:
        print(fallo, file=sys.stderr)
    return 1 if fallos or not paginas else 0


if __name__ == "__main__":
    sys.exit(verificar())
