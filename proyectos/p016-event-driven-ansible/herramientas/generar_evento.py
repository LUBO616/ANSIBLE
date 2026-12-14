#!/usr/bin/env python3
"""Crear un evento sintetico firmado en un archivo nuevo y privado."""
import argparse
import importlib.util
import json
import os
from pathlib import Path
import time
import uuid
spec = importlib.util.spec_from_file_location("eventos_locales", Path(__file__).parents[1] / "fuentes/eventos_locales.py")
fuente = importlib.util.module_from_spec(spec)
spec.loader.exec_module(fuente)
p = argparse.ArgumentParser(description=__doc__)
p.add_argument("--salida", required=True, type=Path)
a = p.parse_args()
if not a.salida.is_absolute() or a.salida.resolve() != a.salida:
    raise SystemExit("La salida debe ser absoluta y no contener enlaces.")
evento = {"id": str(uuid.uuid4()), "instante": int(time.time()),
          "tipo": "servicio_inactivo", "entorno": "dev", "servicio": "lab-web.service"}
sobre = fuente.firmar(evento, fuente.clave_entorno())
fd = os.open(a.salida, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
with os.fdopen(fd, "w") as f:
    f.write(json.dumps(sobre) + "\n")
print(json.dumps({"evento_id": evento["id"], "simulado": True}))
