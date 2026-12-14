#!/usr/bin/env python3
"""Adaptar una solicitud validada de Concert al contrato de lanzamiento P017."""
import argparse
import importlib.util
import json
import os
from pathlib import Path
import re
import uuid
spec = importlib.util.spec_from_file_location("aap_api", Path(__file__).parents[2] / "p017-cicd-aap/herramientas/aap_api.py")
aap = importlib.util.module_from_spec(spec)
spec.loader.exec_module(aap)
CAMPOS = {"id_evento","id_cambio","ambiente","revision","lote_id","lote_sha256","snapshot_previo","aprobacion_dev"}
def transformar(entrada, mapa):
    if not isinstance(entrada,dict) or set(entrada) != CAMPOS:
        raise ValueError("La solicitud no corresponde al contrato Concert-AAP.")
    if str(uuid.UUID(entrada["id_evento"])) != entrada["id_evento"]:
        raise ValueError("ID de evento invalido.")
    if mapa.get("esquema") != 1 or entrada["revision"] != mapa.get("revision_aprobada"):
        raise ValueError("La revision recibida no esta aprobada por el mapa de integracion.")
    ambiente = entrada["ambiente"]
    if ambiente not in ("dev","qa"):
        raise ValueError("Ambiente no autorizado.")
    politica = mapa["ambientes"][ambiente]
    parametros = {
        "p003_lote_id": entrada["lote_id"],
        "p003_lote_sha256": entrada["lote_sha256"],
        "p003_lote_archivo": "/var/lib/p003/artefactos/" + entrada["lote_id"] + ".tar.gz",
        "p003_snapshot_previo": entrada["snapshot_previo"],
    }
    if ambiente == "qa":
        parametros["aprobacion_dev"] = entrada["aprobacion_dev"]
    cfg={"esquema":1,"plantilla":politica["plantilla"],"inventario":politica["inventario"],
         "proyecto":politica["proyecto"],"playbook":"proyectos/p003-parcheo-seguridad/playbooks/02-parcheo-seguridad.yml",
         "revision":entrada["revision"],"ambiente":ambiente,"limite":aap.HOSTS[ambiente],
         "id_cambio":entrada["id_cambio"],"parametros":parametros,"id_evento":entrada["id_evento"]}
    return aap.validar_config(cfg)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--entrada",type=Path,required=True)
    p.add_argument("--mapa",type=Path,required=True)
    p.add_argument("--salida",type=Path,required=True)
    args=p.parse_args()
    cfg=transformar(json.loads(args.entrada.read_text()),json.loads(args.mapa.read_text()))
    if not args.salida.is_absolute() or args.salida.resolve()!=args.salida:
        raise ValueError("La salida debe ser una ruta absoluta sin enlaces.")
    fd=os.open(args.salida,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
    with os.fdopen(fd,"w") as f:
        json.dump(cfg,f,indent=2,ensure_ascii=False)
        f.write("\n")
    print(json.dumps({"preparado":True,"ambiente":cfg["ambiente"],"id_cambio":cfg["id_cambio"]}))
if __name__=="__main__":
    try:
        main()
    except (ValueError,KeyError,OSError,TypeError) as exc:
        raise SystemExit("ERROR: "+str(exc))
