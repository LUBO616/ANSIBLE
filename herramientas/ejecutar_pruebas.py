#!/usr/bin/env python3
"""Lanza las suites locales de cada proyecto en procesos independientes."""
from pathlib import Path
import subprocess
import sys

RAIZ = Path(__file__).resolve().parents[1]


def main():
    directorios = [RAIZ / "pruebas"]
    directorios.extend(sorted((RAIZ / "proyectos").glob("*/pruebas")))
    directorios.extend(sorted((RAIZ / "proyectos").glob("*/tests")))
    fallos = []
    total = 0
    for ruta in directorios:
        if not ruta.is_dir() or not any(ruta.glob("test_*.py")):
            continue
        total += 1
        print(f"Suite: {ruta.relative_to(RAIZ)}", flush=True)
        resultado = subprocess.run(
            [sys.executable, "-m", "unittest", "discover", "-s", str(ruta), "-p", "test_*.py", "-v"],
            cwd=RAIZ, timeout=120, check=False,
        )
        if resultado.returncode:
            fallos.append(str(ruta.relative_to(RAIZ)))
    print(f"Suites: {total - len(fallos)}/{total} correctas")
    return 1 if fallos or total == 0 else 0


if __name__ == "__main__":
    sys.exit(main())
