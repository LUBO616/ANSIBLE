#!/usr/bin/env python3
"""Cliente AAP 2.7: inspeccion y lanzamiento versionado con registro local."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import sqlite3
import ssl
import time
import uuid
from urllib import error, parse, request

API = "/api/controller/v2"
HOSTS = {"dev": "dev01.lab", "qa": "qa01.lab"}
PLAYBOOKS = {
    "proyectos/p017-cicd-aap/playbooks/ejemplo-versionado.yml",
    "proyectos/p003-parcheo-seguridad/playbooks/01-precheck.yml",
    "proyectos/p003-parcheo-seguridad/playbooks/02-parcheo-seguridad.yml",
    "proyectos/p003-parcheo-seguridad/playbooks/03-reinicio-controlado.yml",
    "proyectos/p003-parcheo-seguridad/playbooks/04-postcheck.yml",
}
PARAMETROS = {
    "p003_lote_sha256", "p003_lote_id", "p003_lote_archivo",
    "aprobacion_dev", "p003_snapshot_previo", "autorizar_reinicio", "p003_exigir_kernel_actual",
}
class SinRedirecciones(request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None

class Cliente:
    def __init__(self, url, token, ca=None):
        u = parse.urlsplit(url)
        if u.scheme != "https" or not u.hostname or u.username or u.password or u.query or u.fragment or u.path not in ("", "/"):
            raise ValueError("AAP_URL debe ser un origen HTTPS sin credenciales ni rutas.")
        if not token or any(ord(c) < 33 for c in token):
            raise ValueError("AAP_TOKEN no esta disponible o es invalido.")
        self.url, self.token = url.rstrip("/"), token
        contexto = ssl.create_default_context(cafile=ca or None)
        self.opener = request.build_opener(SinRedirecciones(), request.HTTPSHandler(context=contexto))
    def llamar(self, metodo, ruta, cuerpo=None):
        if not ruta.startswith(API + "/") or ".." in ruta or metodo not in ("GET", "POST"):
            raise ValueError("Operacion API fuera de alcance.")
        datos = None if cuerpo is None else json.dumps(cuerpo).encode()
        req = request.Request(self.url + ruta, data=datos, method=metodo,
            headers={"Authorization":"Bearer " + self.token, "Accept":"application/json", "Content-Type":"application/json"})
        try:
            with self.opener.open(req, timeout=30) as respuesta:
                datos = respuesta.read(4 * 1024**2 + 1)
            if len(datos) > 4 * 1024**2:
                raise ValueError("Respuesta API demasiado grande.")
            return json.loads(datos)
        except error.HTTPError as exc:
            raise RuntimeError(f"API HTTP {exc.code}; revisar permisos, version y ruta. No se reintenta el POST.") from None
        except (error.URLError, TimeoutError) as exc:
            raise RuntimeError("Fallo de transporte TLS/API. Si hubo POST, su resultado puede ser indeterminado; revisar AAP antes de reintentar.") from None

def validar_config(cfg):
    requeridas = {"esquema", "plantilla", "inventario", "proyecto", "playbook", "revision", "ambiente", "limite", "id_cambio", "parametros"}
    if not isinstance(cfg, dict) or not requeridas <= set(cfg) or set(cfg) - requeridas - {"id_evento"} or cfg["esquema"] != 1:
        raise ValueError("Configuracion incompatible.")
    if "id_evento" in cfg:
        if not isinstance(cfg["id_evento"], str) or str(uuid.UUID(cfg["id_evento"])) != cfg["id_evento"]:
            raise ValueError("id_evento debe ser un UUID canonico.")
    if any(type(cfg[k]) is not int or cfg[k] < 1 for k in ("plantilla", "inventario", "proyecto")):
        raise ValueError("Los identificadores AAP deben ser enteros positivos.")
    if not isinstance(cfg["revision"], str) or not re.fullmatch("[a-f0-9]{40}", cfg["revision"]):
        raise ValueError("La revision debe ser el SHA completo del commit aprobado.")
    if cfg["playbook"] not in PLAYBOOKS:
        raise ValueError("Playbook fuera de la lista permitida.")
    if cfg["ambiente"] not in HOSTS or cfg["limite"] != HOSTS[cfg["ambiente"]]:
        raise ValueError("Ambiente y host no corresponden; no se aceptan patrones de hosts.")
    if not re.fullmatch("[A-Za-z0-9][A-Za-z0-9._-]{2,79}", cfg["id_cambio"]):
        raise ValueError("Identificador de cambio invalido.")
    parametros = cfg["parametros"]
    if not isinstance(parametros, dict) or not set(parametros) <= PARAMETROS:
        raise ValueError("Parametros fuera del contrato permitido.")
    for booleano in ("autorizar_reinicio", "p003_exigir_kernel_actual"):
        if booleano in parametros and type(parametros[booleano]) is not bool:
            raise ValueError(booleano + " debe ser booleano.")
    mutador = cfg["playbook"].endswith(("02-parcheo-seguridad.yml", "03-reinicio-controlado.yml"))
    requiere_lote = mutador or cfg["playbook"].endswith("/04-postcheck.yml")
    if requiere_lote:
        if not re.fullmatch("[a-f0-9]{64}", str(parametros.get("p003_lote_sha256", ""))):
            raise ValueError("El cambio necesita el SHA256 del lote aprobado.")
        if not re.fullmatch("P003-[A-Za-z0-9][A-Za-z0-9._-]{0,79}", str(parametros.get("p003_lote_id", ""))):
            raise ValueError("Identificador de lote invalido.")
        esperado = "/var/lib/p003/artefactos/" + parametros["p003_lote_id"] + ".tar.gz"
        if parametros.get("p003_lote_archivo") != esperado:
            raise ValueError("La ruta del lote no corresponde a su identificador.")
    if mutador:
        if not re.fullmatch("[0-9]+:[A-Za-z0-9._-]+", str(parametros.get("p003_snapshot_previo", ""))):
            raise ValueError("Se requiere referencia al snapshot previo.")
        if cfg["ambiente"] == "qa" and not str(parametros.get("aprobacion_dev", "")).strip():
            raise ValueError("QA requiere aprobacion de DEV para el mismo lote.")
    return cfg

def payload(cfg):
    parametros = dict(cfg["parametros"])
    parametros.update({"revision_esperada": cfg["revision"], "ambiente": cfg["ambiente"],
                       "id_cambio": cfg["id_cambio"], "autorizar_cambios": True})
    if "id_evento" in cfg:
        parametros["id_evento"] = cfg["id_evento"]
    return {"limit": cfg["limite"], "extra_vars": parametros}

def inspeccionar(cliente, cfg):
    validar_config(cfg)
    jt = cliente.llamar("GET", f"{API}/job_templates/{cfg['plantilla']}/")
    proyecto = cliente.llamar("GET", f"{API}/projects/{cfg['proyecto']}/")
    arranque = cliente.llamar("GET", f"{API}/job_templates/{cfg['plantilla']}/launch/")
    hosts = cliente.llamar("GET", f"{API}/inventories/{cfg['inventario']}/hosts/?page_size=2")
    if (jt.get("project"), jt.get("inventory"), jt.get("playbook")) != (cfg["proyecto"], cfg["inventario"], cfg["playbook"]):
        raise ValueError("La plantilla no corresponde al proyecto, inventario y playbook autorizados.")
    if not jt.get("ask_limit_on_launch") or not jt.get("ask_variables_on_launch"):
        raise ValueError("Habilitar Prompt on launch para Limit y Variables.")
    if jt.get("job_type") != "run" or jt.get("allow_simultaneous") or jt.get("job_slice_count", 1) != 1:
        raise ValueError("Se exige ejecucion run, sin simultaneidad ni particiones.")
    if jt.get("scm_branch", "") not in ("", cfg["revision"]):
        raise ValueError("La plantilla sobrescribe el commit autorizado.")
    if (proyecto.get("scm_type"), proyecto.get("scm_branch"), proyecto.get("scm_revision")) != ("git", cfg["revision"], cfg["revision"]):
        raise ValueError("El proyecto debe estar fijado y sincronizado al SHA aprobado.")
    if proyecto.get("scm_update_on_launch"):
        raise ValueError("Deshabilitar Update revision on launch en este proyecto fijado.")
    if hosts.get("count") != 1 or len(hosts.get("results", [])) != 1:
        raise ValueError("Se requiere un inventario de un unico host por ambiente.")
    host = hosts["results"][0]
    if host.get("name") != cfg["limite"] or host.get("enabled") is not True:
        raise ValueError("El host no corresponde al limite o esta deshabilitado.")
    if arranque.get("passwords_needed_to_start") or arranque.get("credential_needed_to_start") or arranque.get("inventory_needed_to_start"):
        raise ValueError("La plantilla tiene credenciales o entradas pendientes.")
    if set(arranque.get("variables_needed_to_start", [])) - set(payload(cfg)["extra_vars"]):
        raise ValueError("Faltan variables requeridas por la plantilla.")
    return {"plantilla": cfg["plantilla"], "inventario": cfg["inventario"], "revision": cfg["revision"],
            "limite": cfg["limite"], "precheck": "correcto"}

def verificar_host(cliente, job, host_esperado):
    resumen = cliente.llamar("GET", f"{API}/jobs/{job}/job_host_summaries/?page_size=2")
    if resumen.get("count") != 1 or len(resumen.get("results", [])) != 1:
        raise ValueError("El trabajo no tiene un resumen de ejecucion para un unico host.")
    host = resumen["results"][0]
    nombre = host.get("host_name") or host.get("summary_fields", {}).get("host", {}).get("name")
    if nombre != host_esperado or host.get("failed") is not False:
        raise ValueError("El resumen no corresponde al host esperado o contiene un fallo.")
    if any(type(host.get(k)) is not int or host[k] <= 0 for k in ("ok", "processed")):
        raise ValueError("El trabajo no acredita tareas ejecutadas sobre el host.")
    if any(host.get(k, -1) != 0 for k in ("dark", "failures", "ignored", "rescued")):
        raise ValueError("El resumen contiene errores, inalcanzables o tareas recuperadas/ignoradas.")
    return {"host": nombre, "ok": host["ok"], "processed": host["processed"]}

def registrar(ruta, cfg):
    p = Path(ruta)
    if not p.is_absolute() or p.resolve() != p or not p.parent.is_dir() or p.parent.stat().st_mode & 0o077:
        raise ValueError("El registro requiere un directorio privado existente (0700).")
    if not p.exists():
        fd = os.open(p, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
        os.close(fd)
    if p.stat().st_mode & 0o077:
        raise ValueError("El registro debe tener permisos 0600.")
    db = sqlite3.connect(p)
    db.execute("CREATE TABLE IF NOT EXISTS solicitudes (clave TEXT PRIMARY KEY, estado TEXT NOT NULL, job INTEGER)")
    clave = ("evento:" + cfg["id_evento"]) if "id_evento" in cfg else hashlib.sha256(json.dumps(cfg, sort_keys=True).encode()).hexdigest()
    try:
        with db:
            db.execute("INSERT INTO solicitudes VALUES (?, 'reservado', NULL)", (clave,))
    except sqlite3.IntegrityError:
        db.close()
        raise ValueError("Solicitud ya registrada. Revisar AAP y el registro antes de autorizar otro intento.") from None
    return db, clave

def lanzar(cliente, cfg, autorizar=False, registro=None, espera=0):
    if autorizar is not True:
        raise ValueError("Lanzar requiere --autorizar-cambios.")
    if not registro:
        raise ValueError("Lanzar requiere un registro persistente privado.")
    inspeccionar(cliente, cfg)
    db, clave = registrar(registro, cfg)
    try:
        resultado = cliente.llamar("POST", f"{API}/job_templates/{cfg['plantilla']}/launch/", payload(cfg))
        job = resultado.get("job", resultado.get("id"))
        if type(job) is not int or job < 1:
            raise RuntimeError("Respuesta de lanzamiento indeterminada; revisar AAP.")
        with db:
            db.execute("UPDATE solicitudes SET estado='lanzado', job=? WHERE clave=?", (job, clave))
        if resultado.get("ignored_fields"):
            raise RuntimeError(f"Trabajo {job}: AAP ignoro parametros. Revisar inmediatamente; no relanzar.")
        if espera <= 0:
            return {"job": job, "estado": "lanzado", "id_cambio": cfg["id_cambio"]}
        fin = time.monotonic() + espera
        while time.monotonic() < fin:
            estado = cliente.llamar("GET", f"{API}/jobs/{job}/")
            revision = estado.get("scm_revision")
            if revision and revision != cfg["revision"]:
                raise RuntimeError(f"Trabajo {job}: revision distinta de la autorizada.")
            if estado.get("status") == "successful":
                if revision != cfg["revision"] or estado.get("inventory") != cfg["inventario"]:
                    raise RuntimeError(f"Trabajo {job}: evidencia de revision/inventario inconsistente.")
                verificar_host(cliente, job, cfg["limite"])
                with db:
                    db.execute("UPDATE solicitudes SET estado='successful' WHERE clave=?", (clave,))
                return {"job": job, "estado": "successful", "revision": revision,
                        "id_cambio": cfg["id_cambio"], "inicio": estado.get("started"), "fin": estado.get("finished")}
            if estado.get("status") in {"failed", "error", "canceled"}:
                raise RuntimeError(f"Trabajo {job} termino en estado {estado['status']}.")
            time.sleep(3)
        raise RuntimeError(f"Trabajo {job}: espera agotada; consultar su estado, no relanzar.")
    finally:
        db.close()

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--config", type=Path, required=True)
    p.add_argument("--validar-config", action="store_true", help="Validacion local sin red")
    p.add_argument("--lanzar", action="store_true")
    p.add_argument("--autorizar-cambios", action="store_true")
    p.add_argument("--registro")
    p.add_argument("--esperar", type=int, default=0)
    a = p.parse_args()
    cfg = validar_config(json.loads(a.config.read_text()))
    if not 0 <= a.esperar <= 7200:
        raise ValueError("La espera debe estar entre cero y 7200 segundos.")
    if a.validar_config:
        if a.lanzar:
            raise ValueError("La validacion local no permite lanzamiento.")
        resultado = {"configuracion_valida": True, "revision": cfg["revision"], "limite": cfg["limite"]}
    else:
        cliente = Cliente(os.environ.get("AAP_URL",""), os.environ.get("AAP_TOKEN",""), os.environ.get("AAP_CA_BUNDLE"))
        resultado = lanzar(cliente, cfg, a.autorizar_cambios, a.registro, a.esperar) if a.lanzar else inspeccionar(cliente, cfg)
    print(json.dumps(resultado, ensure_ascii=False))
if __name__ == "__main__":
    try:
        main()
    except (ValueError, RuntimeError, OSError) as exc:
        raise SystemExit("ERROR: " + str(exc))
