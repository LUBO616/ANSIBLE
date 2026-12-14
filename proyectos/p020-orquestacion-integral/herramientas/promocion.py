#!/usr/bin/env python3
"""Comprobar una aprobacion firmada y resultados DEV antes de promover el mismo lote a QA."""
import argparse
from datetime import datetime
import hashlib
import hmac
import importlib.util
import json
import os
from pathlib import Path
import re
import time
S=importlib.util.spec_from_file_location("aap_api",Path(__file__).parents[2]/"p017-cicd-aap/herramientas/aap_api.py")
aap=importlib.util.module_from_spec(S)
S.loader.exec_module(aap)
CAMPOS={"esquema","id_aprobacion","id_cambio","aprobador","revision","lote_id","lote_sha256",
        "job_dev_aplicar","job_dev_postcheck","inventario_dev","plantilla_qa","inventario_qa",
        "proyecto","emitida","vigente_hasta","evidencia_observabilidad"}
def clave():
    try:
        resultado=bytes.fromhex(os.environ.get("PROMOCION_HMAC_KEY",""))
    except ValueError:
        raise ValueError("PROMOCION_HMAC_KEY debe ser hexadecimal.") from None
    if len(resultado)<32:
        raise ValueError("Se requiere una clave de aprobacion de al menos 32 bytes.")
    return resultado
def canonico(datos):
    return json.dumps(datos,sort_keys=True,separators=(",",":"),ensure_ascii=False).encode()
def validar_datos(d,ahora=None):
    ahora=int(time.time()) if ahora is None else ahora
    if not isinstance(d,dict) or set(d)!=CAMPOS or d["esquema"]!=1:
        raise ValueError("Esquema de aprobacion incompatible.")
    for k in ("id_aprobacion","id_cambio"):
        if not isinstance(d[k],str) or not re.fullmatch("[A-Za-z0-9][A-Za-z0-9._-]{2,79}",d[k]):
            raise ValueError("Identificador de aprobacion invalido.")
    if not re.fullmatch("P003-[A-Za-z0-9][A-Za-z0-9._-]{0,79}", d["lote_id"]):
        raise ValueError("El identificador debe pertenecer a un lote P003.")
    if not re.fullmatch("[a-f0-9]{40}",str(d["revision"])) or not re.fullmatch("[a-f0-9]{64}",str(d["lote_sha256"])):
        raise ValueError("Revision o hash del lote invalido.")
    for k in ("job_dev_aplicar","job_dev_postcheck","inventario_dev","plantilla_qa","inventario_qa","proyecto","emitida","vigente_hasta"):
        if type(d[k]) is not int or d[k]<1:
            raise ValueError("Identificador o fecha invalida.")
    if d["job_dev_aplicar"]==d["job_dev_postcheck"]:
        raise ValueError("La aplicacion y postcheck deben ser trabajos distintos.")
    if not d["emitida"]-30<=ahora<=d["vigente_hasta"] or not 0<d["vigente_hasta"]-d["emitida"]<=28800:
        raise ValueError("Aprobacion vencida, futura o con vigencia mayor de ocho horas.")
    if not isinstance(d["aprobador"],str) or not d["aprobador"].strip() or len(d["aprobador"])>100:
        raise ValueError("Se requiere una referencia de aprobador.")
    if not isinstance(d["evidencia_observabilidad"],str) or not d["evidencia_observabilidad"].strip():
        raise ValueError("Se requiere referencia a la revision de observabilidad.")
    return d
def firmar(d,key,ahora=None):
    validar_datos(d,ahora)
    return {"aprobacion":d,"firma":hmac.new(key,canonico(d),hashlib.sha256).hexdigest()}
def comprobar(sobre,cfg,lote,key,ahora=None):
    aap.validar_config(cfg)
    if set(sobre)!={"aprobacion","firma"} or not isinstance(sobre["firma"],str):
        raise ValueError("Sobre de aprobacion invalido.")
    d=sobre["aprobacion"]
    if not hmac.compare_digest(hmac.new(key,canonico(d),hashlib.sha256).hexdigest(),sobre["firma"]):
        raise ValueError("Firma de aprobacion invalida.")
    validar_datos(d,ahora)
    if cfg["ambiente"]!="qa" or not cfg["playbook"].endswith("/02-parcheo-seguridad.yml"):
        raise ValueError("La promocion admite solamente la aplicacion del lote en QA.")
    esperado={"id_cambio":cfg["id_cambio"],"revision":cfg["revision"],"plantilla_qa":cfg["plantilla"],
              "inventario_qa":cfg["inventario"],"proyecto":cfg["proyecto"],
              "lote_id":cfg["parametros"].get("p003_lote_id"),"lote_sha256":cfg["parametros"].get("p003_lote_sha256")}
    if any(d[k]!=v for k,v in esperado.items()) or cfg["parametros"].get("aprobacion_dev")!=d["id_aprobacion"]:
        raise ValueError("La aprobacion no corresponde a la solicitud QA.")
    h=hashlib.sha256()
    with Path(lote).open("rb") as f:
        for bloque in iter(lambda:f.read(1024*1024),b""):
            h.update(bloque)
    if h.hexdigest()!=d["lote_sha256"]:
        raise ValueError("El artefacto no coincide con el lote aprobado.")
    return d
def fecha(texto):
    if not isinstance(texto,str):
        raise ValueError("Falta fecha de ejecucion AAP.")
    dato=datetime.fromisoformat(texto.replace("Z","+00:00"))
    if dato.tzinfo is None:
        raise ValueError("La fecha AAP debe incluir zona horaria.")
    return dato
def verificar_dev(cliente,d):
    trabajos=[]
    for campo,playbook in (("job_dev_aplicar","02-parcheo-seguridad.yml"),("job_dev_postcheck","04-postcheck.yml")):
        job=cliente.llamar("GET",f"{aap.API}/jobs/{d[campo]}/")
        if job.get("status")!="successful" or job.get("scm_revision")!=d["revision"]:
            raise ValueError("DEV no tiene ejecucion exitosa con la revision aprobada.")
        if job.get("inventory")!=d["inventario_dev"] or job.get("project")!=d["proyecto"] or job.get("limit")!="dev01.lab":
            raise ValueError("El trabajo DEV corresponde a otro alcance.")
        if job.get("playbook")!="proyectos/p003-parcheo-seguridad/playbooks/"+playbook:
            raise ValueError("No corresponde el playbook de evidencia DEV.")
        variables=job.get("extra_vars",{})
        if isinstance(variables,str):
            variables=json.loads(variables)
        requerido={"ambiente":"dev","id_cambio":d["id_cambio"],"revision_esperada":d["revision"],
                   "p003_lote_sha256":d["lote_sha256"],"p003_lote_id":d["lote_id"]}
        if not isinstance(variables,dict) or any(variables.get(k)!=v for k,v in requerido.items()):
            raise ValueError("Los trabajos DEV no usaron el mismo cambio y lote.")
        if campo == "job_dev_postcheck" and variables.get("p003_exigir_kernel_actual") is not True:
            raise ValueError("El postcheck DEV debe exigir el kernel vigente.")
        aap.verificar_host(cliente, d[campo], "dev01.lab")
        evidencia = job.get("artifacts", {}).get("p003_evidencia", {})
        esperado = {"etapa": "aplicacion" if campo == "job_dev_aplicar" else "postcheck",
                    "ambiente": "dev", "id_cambio": d["id_cambio"], "revision": d["revision"],
                    "lote": d["lote_id"], "sha256": d["lote_sha256"], "host": "dev01.lab"}
        if not isinstance(evidencia, dict) or any(evidencia.get(k) != v for k, v in esperado.items()):
            raise ValueError("Falta evidencia final P003 concordante con el cambio.")
        if not re.fullmatch("[a-f0-9]{64}", str(evidencia.get("huella_rpm", ""))):
            raise ValueError("La evidencia no incluye la huella RPM.")
        if campo == "job_dev_postcheck" and evidencia.get("kernel_validado") is not True:
            raise ValueError("La evidencia final no acredita validacion de kernel.")
        trabajos.append(job)
    if trabajos[0]["artifacts"]["p003_evidencia"]["huella_rpm"] != trabajos[1]["artifacts"]["p003_evidencia"]["huella_rpm"]:
        raise ValueError("La huella RPM cambio entre aplicacion y postcheck.")
    if fecha(trabajos[1].get("started"))<fecha(trabajos[0].get("finished")):
        raise ValueError("El postcheck DEV no ocurrio despues de la aplicacion.")
    return {"dev_aplicar":d["job_dev_aplicar"],"dev_postcheck":d["job_dev_postcheck"],"dev_verificado":True}
def main():
    p=argparse.ArgumentParser(description=__doc__)
    sub=p.add_subparsers(dest="operacion",required=True)
    f=sub.add_parser("firmar")
    f.add_argument("--entrada",type=Path,required=True)
    f.add_argument("--salida",type=Path,required=True)
    f.add_argument("--autorizar-promocion",action="store_true")
    for nombre in ("revisar","ejecutar"):
        a=sub.add_parser(nombre)
        a.add_argument("--aprobacion",type=Path,required=True)
        a.add_argument("--config-qa",type=Path,required=True)
        a.add_argument("--lote",type=Path,required=True)
        a.add_argument("--autorizar-cambios",action="store_true")
        a.add_argument("--registro")
        a.add_argument("--esperar",type=int,default=1800)
    args=p.parse_args()
    if args.operacion=="firmar":
        if args.autorizar_promocion is not True:
            raise ValueError("Firmar requiere --autorizar-promocion.")
        sobre=firmar(json.loads(args.entrada.read_text()),clave())
        if not args.salida.is_absolute() or args.salida.resolve()!=args.salida:
            raise ValueError("La salida debe ser una ruta absoluta sin enlaces.")
        fd=os.open(args.salida,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600)
        with os.fdopen(fd,"w") as archivo:
            json.dump(sobre,archivo,indent=2,ensure_ascii=False)
            archivo.write("\n")
        resultado={"aprobacion":sobre["aprobacion"]["id_aprobacion"],"firmada":True}
    else:
        if not 0<=args.esperar<=7200:
            raise ValueError("Tiempo de espera fuera de rango.")
        cfg=json.loads(args.config_qa.read_text())
        d=comprobar(json.loads(args.aprobacion.read_text()),cfg,args.lote,clave())
        cliente=aap.Cliente(os.environ.get("AAP_URL",""),os.environ.get("AAP_TOKEN",""),os.environ.get("AAP_CA_BUNDLE"))
        evidencia=verificar_dev(cliente,d)
        precheck=aap.inspeccionar(cliente,cfg)
        if args.operacion=="ejecutar":
            resultado=aap.lanzar(cliente,cfg,args.autorizar_cambios,args.registro,args.esperar)
            resultado["dev"]=evidencia
        else:
            resultado={"aprobacion_verificada":True,"dev":evidencia,"qa":precheck,"cambios_ejecutados":False}
    print(json.dumps(resultado,ensure_ascii=False))
if __name__=="__main__":
    try:
        main()
    except (ValueError,RuntimeError,OSError,KeyError,TypeError) as exc:
        raise SystemExit("ERROR: "+str(exc))
