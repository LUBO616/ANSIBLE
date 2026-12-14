#!/usr/bin/env python3
"""Ejecuta syntax-check sobre todos los playbooks, sin conexiones remotas."""
from pathlib import Path
import os
import shutil
import subprocess
import sys

import yaml

RAIZ = Path(__file__).resolve().parents[1]


def main():
    binario = shutil.which("ansible-playbook")
    if not binario:
        print("Instalar requirements-ci.txt en el entorno de validación.", file=sys.stderr)
        return 2
    entorno = os.environ.copy()
    entorno["ANSIBLE_NOCOLOR"] = "1"
    fallos = []
    total = 0
    for ruta in sorted((RAIZ / "proyectos").rglob("*.yml")):
        if "playbooks" not in ruta.parts:
            continue
        contenido = yaml.safe_load(ruta.read_text())
        if not isinstance(contenido, list) or not any(
            isinstance(p, dict) and ("hosts" in p or "ansible.builtin.import_playbook" in p or "import_playbook" in p)
            for p in contenido
        ):
            continue
        total += 1
        resultado = subprocess.run(
            [binario, "--syntax-check", "-i", str(RAIZ / "inventarios/ejemplo/hosts.yml"), str(ruta)],
            cwd=RAIZ, env=entorno, text=True, capture_output=True, timeout=60,
        )
        if resultado.returncode:
            fallos.append(str(ruta.relative_to(RAIZ)))
            print(resultado.stdout + resultado.stderr, file=sys.stderr)
    print(f"Sintaxis: {total - len(fallos)}/{total} playbooks correctos")
    for fallo in fallos:
        print(f"FALLO: {fallo}", file=sys.stderr)
    return 1 if fallos or total == 0 else 0


if __name__ == "__main__":
    sys.exit(main())
