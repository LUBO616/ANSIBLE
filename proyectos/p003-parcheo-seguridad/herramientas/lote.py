#!/usr/bin/env python3
"""Lotes inmutables de parches EL10: resolver, verificar y aplicar sin repos remotos."""

from __future__ import annotations

import argparse
from contextlib import redirect_stdout
from datetime import datetime, timezone
import gzip
import hashlib
from functools import cmp_to_key
import json
import os
from pathlib import Path, PurePosixPath
import platform
import re
import shutil
import stat
import subprocess
import sys
import tarfile
import tempfile


ESQUEMA = 1
MAX_MANIFIESTO = 4 * 1024 * 1024
MAX_ARCHIVOS = 4096
MAX_BYTES = 64 * 1024**3
ID_LOTE = re.compile(r"P003-[A-Za-z0-9][A-Za-z0-9._-]{0,79}\Z")
SHA256 = re.compile(r"[0-9a-f]{64}\Z")
SHA_GIT = re.compile(r"[0-9a-f]{40}\Z")
FORMATO_RPM = "%{NAME}-%{EPOCHNUM}:%{VERSION}-%{RELEASE}.%{ARCH}\\n"
POLITICA = {
    "filtro": "security",
    "best": True,
    "install_weak_deps": False,
    "installonly_limit": 0,
    "allow_erasing": False,
    "gpgcheck": True,
    "localpkg_gpgcheck": True,
}


class ErrorLote(RuntimeError):
    """Rechazo de una precondición; no autoriza continuar una transacción."""


def exigir(condicion: bool, mensaje: str) -> None:
    if not condicion:
        raise ErrorLote(mensaje)


def canonico(objeto: object) -> bytes:
    return json.dumps(objeto, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode()


def huella_paquetes(paquetes: list[str]) -> str:
    return hashlib.sha256(canonico(sorted(paquetes))).hexdigest()


def sha_archivo(ruta: Path) -> str:
    with ruta.open("rb") as entrada:
        return hashlib.file_digest(entrada, "sha256").hexdigest()


def sin_claves_duplicadas(pares: list[tuple[str, object]]) -> dict:
    salida = {}
    for clave, valor in pares:
        exigir(clave not in salida, f"Clave JSON duplicada: {clave}")
        salida[clave] = valor
    return salida


def leer_json(contenido: bytes) -> dict:
    exigir(len(contenido) <= MAX_MANIFIESTO, "Manifiesto demasiado grande")
    try:
        objeto = json.loads(contenido, object_pairs_hook=sin_claves_duplicadas)
    except (ValueError, UnicodeError) as exc:
        raise ErrorLote("Manifiesto JSON inválido") from exc
    exigir(isinstance(objeto, dict), "El manifiesto debe ser un objeto JSON")
    return objeto


def validar_nevras(
    valores: object, campo: str, vacio: bool = False, *, admitir_claves_gpg: bool = False
) -> list[str]:
    exigir(isinstance(valores, list), f"{campo}: se requiere una lista")
    exigir(vacio or bool(valores), f"{campo}: lista vacía")
    for valor in valores:
        exigir(isinstance(valor, str), f"{campo}: NEVRA no textual")
        if re.match(r"gpg-pubkey-[0-9]+:", valor):
            exigir(admitir_claves_gpg, f"{campo}: clave GPG no admitida en la transacción")
            exigir(
                bool(re.fullmatch(r"gpg-pubkey-0:[0-9a-f]{8}-[0-9a-f]{8}\.\(none\)", valor)),
                f"{campo}: registro de clave GPG inválido: {valor!r}",
            )
            continue
        exigir(
            bool(re.fullmatch(r"[A-Za-z0-9+_.~^%-]+-[0-9]+:[A-Za-z0-9+_.~^%-]+-[A-Za-z0-9+_.~^%-]+\.[A-Za-z0-9_]+", valor)),
            f"{campo}: NEVRA inválida: {valor!r}",
        )
    exigir(valores == sorted(set(valores)), f"{campo}: lista desordenada o duplicada")
    return valores


def paquetes_esperados(manifiesto: dict) -> list[str]:
    base = set(manifiesto["linea_base"]["paquetes"])
    return sorted((base - set(manifiesto["transaccion"]["retirar"])) | set(manifiesto["transaccion"]["instalar"]))


def validar_manifiesto(manifiesto: dict) -> dict:
    exigir(type(manifiesto.get("esquema")) is int and manifiesto["esquema"] == ESQUEMA, "Versión de manifiesto no admitida")
    exigir(manifiesto.get("proyecto") == "P003", "Proyecto de manifiesto incorrecto")
    exigir(bool(ID_LOTE.fullmatch(str(manifiesto.get("lote", "")))), "Identificador de lote inválido")
    politica = manifiesto.get("politica")
    exigir(isinstance(politica, dict) and politica == POLITICA, "Política de resolución no admitida")
    exigir(all(type(politica[k]) is type(v) for k, v in POLITICA.items()), "Tipos de política no admitidos")
    exigir(isinstance(manifiesto.get("plataforma"), dict), "Falta plataforma")
    exigir(isinstance(manifiesto.get("linea_base"), dict), "Falta línea base")
    exigir(isinstance(manifiesto.get("transaccion"), dict), "Falta transacción")
    exigir(manifiesto["plataforma"].get("id") in {"rhel", "rocky"}, "Distribución no admitida")
    exigir(str(manifiesto["plataforma"].get("version", "")).split(".")[0] == "10", "Se requiere EL10")
    exigir(manifiesto["plataforma"].get("arquitectura") == "x86_64", "Se requiere x86_64")
    base = validar_nevras(manifiesto["linea_base"].get("paquetes"), "linea_base", admitir_claves_gpg=True)
    instalar = validar_nevras(manifiesto["transaccion"].get("instalar"), "instalar")
    retirar = validar_nevras(manifiesto["transaccion"].get("retirar"), "retirar", vacio=True)
    exigir(manifiesto["linea_base"].get("sha256") == huella_paquetes(base), "Huella de línea base inconsistente")
    exigir(set(retirar) <= set(base), "Se pretende retirar un paquete ajeno a la línea base")
    exigir(not (set(instalar) & set(base)), "Reinstalación de una NEVRA existente no admitida")
    exigir(isinstance(manifiesto.get("archivos"), list) and manifiesto["archivos"], "Lote sin RPMs")
    exigir(len(manifiesto["archivos"]) < MAX_ARCHIVOS, "Demasiados RPMs")
    rutas, nevras, total = set(), set(), 0
    for archivo in manifiesto["archivos"]:
        exigir(isinstance(archivo, dict), "Entrada de archivo inválida")
        ruta = archivo.get("ruta", "")
        exigir(isinstance(ruta, str) and bool(re.fullmatch(r"rpms/[A-Za-z0-9][A-Za-z0-9+_.~^%-]*\.rpm", ruta)), "Ruta RPM inválida")
        exigir(PurePosixPath(ruta).parts[0] == "rpms" and ".." not in PurePosixPath(ruta).parts, "Ruta fuera del lote")
        exigir(ruta not in rutas, "Ruta RPM duplicada")
        exigir(bool(SHA256.fullmatch(str(archivo.get("sha256", "")))), "SHA-256 de RPM inválido")
        exigir(type(archivo.get("bytes")) is int and 0 < archivo["bytes"] <= MAX_BYTES, "Tamaño RPM inválido")
        exigir(archivo.get("nevra") in instalar and archivo["nevra"] not in nevras, "NEVRA de RPM inconsistente")
        rutas.add(ruta)
        nevras.add(archivo["nevra"])
        total += archivo["bytes"]
    exigir(nevras == set(instalar), "Faltan RPMs para la transacción")
    exigir(total <= MAX_BYTES, "Lote excede 64 GiB")
    return manifiesto


def miembros_validos(tar: tarfile.TarFile) -> dict[str, tarfile.TarInfo]:
    miembros = tar.getmembers()
    exigir(0 < len(miembros) <= MAX_ARCHIVOS, "Cantidad de entradas tar no admitida")
    salida = {}
    total = 0
    for miembro in miembros:
        exigir(miembro.isfile() and not miembro.issym() and not miembro.islnk(), "El lote solo admite archivos regulares")
        exigir(miembro.name not in salida, "Entrada tar duplicada")
        exigir(miembro.name == "manifiesto.json" or bool(re.fullmatch(r"rpms/[A-Za-z0-9][A-Za-z0-9+_.~^%-]*\.rpm", miembro.name)), "Ruta tar no admitida")
        exigir(0 <= miembro.size <= MAX_BYTES, "Tamaño tar no admitido")
        total += miembro.size
        salida[miembro.name] = miembro
    exigir(total <= MAX_BYTES + MAX_MANIFIESTO, "Contenido tar demasiado grande")
    exigir("manifiesto.json" in salida, "No existe manifiesto.json")
    exigir(salida["manifiesto.json"].size <= MAX_MANIFIESTO, "Manifiesto demasiado grande")
    return salida


def verificar_archivo(ruta: Path, sha256_esperado: str, lote_id: str | None = None) -> dict:
    exigir(bool(SHA256.fullmatch(sha256_esperado)), "Se requiere un SHA-256 aprobado de 64 caracteres")
    exigir(ruta.is_file() and not ruta.is_symlink(), "El artefacto debe ser un archivo regular")
    with ruta.open("rb") as entrada:
        exigir(hashlib.file_digest(entrada, "sha256").hexdigest() == sha256_esperado, "SHA-256 del artefacto no coincide")
        entrada.seek(0)
        with tarfile.open(fileobj=entrada, mode="r:gz") as tar:
            miembros = miembros_validos(tar)
            manifiesto = validar_manifiesto(leer_json(tar.extractfile(miembros["manifiesto.json"]).read()))
            if lote_id is not None:
                exigir(manifiesto["lote"] == lote_id, "Identificador distinto al lote aprobado")
            esperados = {f["ruta"]: f for f in manifiesto["archivos"]}
            exigir(set(miembros) == {"manifiesto.json", *esperados}, "Contenido adicional o faltante en tar")
            for nombre, archivo in esperados.items():
                exigir(miembros[nombre].size == archivo["bytes"], f"Tamaño incorrecto: {nombre}")
                with tar.extractfile(miembros[nombre]) as datos:
                    exigir(hashlib.file_digest(datos, "sha256").hexdigest() == archivo["sha256"], f"RPM alterado: {nombre}")
    return manifiesto


def extraer_archivo(ruta: Path, destino: Path, manifiesto: dict) -> None:
    """Extrae entradas regulares previamente verificadas; nunca usa extractall."""
    esperados = {f["ruta"]: f for f in manifiesto["archivos"]}
    with tarfile.open(ruta, "r:gz") as tar:
        miembros = miembros_validos(tar)
        exigir(set(miembros) == {"manifiesto.json", *esperados}, "El lote cambió durante la extracción")
        for nombre, metadatos in esperados.items():
            salida = destino / nombre
            salida.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
            with tar.extractfile(miembros[nombre]) as entrada, salida.open("xb") as archivo:
                shutil.copyfileobj(entrada, archivo)
            salida.chmod(0o600)
            exigir(salida.stat().st_size == metadatos["bytes"], "Tamaño cambió al extraer")
            exigir(sha_archivo(salida) == metadatos["sha256"], "SHA-256 cambió al extraer")


def ejecutar(argumentos: list[str]) -> str:
    resultado = subprocess.run(argumentos, check=False, text=True, capture_output=True, timeout=120)
    exigir(resultado.returncode == 0, f"Falló {argumentos[0]}: {resultado.stderr.strip()[:800]}")
    return resultado.stdout


def rpm_instalados() -> list[str]:
    valores = sorted(ejecutar(["/usr/bin/rpm", "-qa", "--qf", FORMATO_RPM]).splitlines())
    return validar_nevras(valores, "RPMDB", admitir_claves_gpg=True)


def plataforma_actual() -> dict:
    datos = platform.freedesktop_os_release()
    perfil = {"id": datos.get("ID"), "version": datos.get("VERSION_ID"), "arquitectura": platform.machine()}
    exigir(perfil["id"] in {"rhel", "rocky"}, "Este proyecto solo admite RHEL y Rocky Linux")
    exigir(str(perfil["version"]).split(".")[0] == "10" and perfil["arquitectura"] == "x86_64", "Se requiere EL10 x86_64")
    return perfil


def estado_baseline(manifiesto: dict, actuales: list[str]) -> str:
    if actuales == manifiesto["linea_base"]["paquetes"]:
        return "linea_base"
    if actuales == paquetes_esperados(manifiesto):
        return "aplicado"
    raise ErrorLote("La RPMDB difiere de la línea base y del resultado aprobado; no se recalcula el lote")


def exigir_root() -> None:
    exigir(os.geteuid() == 0, "Operación requerida como root mediante sudo/become")


def proteger_artefacto(ruta: Path) -> None:
    exigir(ruta.is_absolute() and not ruta.is_symlink(), "Ruta absoluta regular requerida")
    for componente in (ruta, *ruta.parents):
        datos = componente.lstat()
        exigir(not stat.S_ISLNK(datos.st_mode), "No se admiten enlaces simbólicos en la ruta")
        exigir(datos.st_uid == 0 and not (datos.st_mode & 0o022), "Artefacto y directorios deben ser de root, sin escritura de grupo/otros")


def nueva_base():
    try:
        import dnf
    except ImportError as exc:
        raise ErrorLote("Falta la API Python de DNF4 (python3-dnf); no se instala automáticamente") from exc
    exigir(str(dnf.__version__).split(".")[0] == "4", "Se requiere DNF4; DNF5 necesita otro adaptador")
    base = dnf.Base()
    base.conf.read()
    base.conf.substitutions.update_from_etc(base.conf.installroot, base.conf.varsdir)
    base.conf.best = True
    base.conf.install_weak_deps = False
    base.conf.installonly_limit = 0
    base.conf.gpgcheck = True
    base.conf.localpkg_gpgcheck = True
    base.conf.diskspacecheck = True
    base.conf.assumeyes = False
    base.conf.tsflags = []
    return base


def nevra(paquete) -> str:
    return f"{paquete.name}-{int(paquete.epoch or 0)}:{paquete.version}-{paquete.release}.{paquete.arch}"


def transaccion_resuelta(base) -> dict:
    import dnf.transaction
    prohibidas = {dnf.transaction.PKG_DOWNGRADE, dnf.transaction.PKG_DOWNGRADED, dnf.transaction.PKG_REINSTALL, dnf.transaction.PKG_REINSTALLED}
    exigir(not any(item.action in prohibidas for item in base.transaction), "Downgrade o reinstalación no admitidos")
    return {
        "instalar": validar_nevras(sorted(nevra(p) for p in base.transaction.install_set), "instalar", vacio=True),
        "retirar": validar_nevras(sorted(nevra(p) for p in base.transaction.remove_set), "retirar", vacio=True),
    }


def verificar_firmas(base, paquetes) -> None:
    for paquete in paquetes:
        resultado, detalle = base.package_signature_check(paquete)
        exigir(resultado == 0, f"Firma GPG no validada en {nevra(paquete)}: {detalle}")


def crear_tar(destino: Path, temporal: Path, manifiesto: dict) -> None:
    contenido = canonico(manifiesto) + b"\n"
    (temporal / "manifiesto.json").write_bytes(contenido)
    with destino.open("xb") as archivo, gzip.GzipFile(fileobj=archivo, mode="wb", filename="", mtime=0) as comprimido:
        with tarfile.open(fileobj=comprimido, mode="w|") as tar:
            for nombre in ["manifiesto.json", *sorted(f["ruta"] for f in manifiesto["archivos"])]:
                ruta = temporal / nombre
                info = tarfile.TarInfo(nombre)
                info.size = ruta.stat().st_size
                info.mode, info.uid, info.gid, info.mtime = 0o600, 0, 0, 0
                with ruta.open("rb") as entrada:
                    tar.addfile(info, entrada)
    destino.chmod(0o600)


def preparar(args) -> dict:
    exigir_root()
    exigir(bool(ID_LOTE.fullmatch(args.lote)), "Identificador de lote inválido")
    repos = args.repos.split(",")
    exigir(all(re.fullmatch(r"[A-Za-z0-9_.:-]+", repo) for repo in repos) and len(set(repos)) == len(repos), "Lista explícita de repos requerida")
    destino = Path(args.salida)
    exigir(destino.is_absolute() and destino.parent.is_dir() and not destino.exists(), "La salida debe ser absoluta, nueva y en un directorio existente")
    antes, perfil = rpm_instalados(), plataforma_actual()
    with tempfile.TemporaryDirectory(prefix=".p003-preparar-", dir=destino.parent) as carpeta:
        temporal = Path(carpeta)
        (temporal / "rpms").mkdir(mode=0o700)
        with nueva_base() as base:
            base.conf.keepcache = True
            base.read_all_repos()
            exigir(set(repos) <= set(base.repos.keys()), "Algún repo solicitado no está configurado")
            for repo in base.repos.values():
                if repo.id in repos:
                    repo.enable()
                    repo.gpgcheck = True
                    repo.skip_if_unavailable = False
                    repo.metadata_expire = 0
                else:
                    repo.disable()
            base.fill_sack(load_system_repo=True, load_available_repos=True)
            base.add_security_filters("gte", types=["security"])
            base.upgrade_all()
            exigir(base.resolve(allow_erasing=False), "No hay transacción de seguridad resoluble; no se genera un lote vacío")
            transaccion = transaccion_resuelta(base)
            exigir(transaccion["instalar"], "Lote sin instalaciones")
            paquetes = sorted(base.transaction.install_set, key=nevra)
            base.download_packages(paquetes)
            verificar_firmas(base, paquetes)
            archivos = []
            for indice, paquete in enumerate(paquetes):
                origen = Path(paquete.localPkg())
                nombre = f"rpms/{indice:04d}-{paquete.name}-{paquete.version}-{paquete.release}.{paquete.arch}.rpm"
                salida = temporal / nombre
                shutil.copyfile(origen, salida)
                archivos.append({"ruta": nombre, "nevra": nevra(paquete), "sha256": sha_archivo(salida), "bytes": salida.stat().st_size, "repositorio": paquete.reponame})
        exigir(rpm_instalados() == antes, "La RPMDB cambió durante la preparación")
        manifiesto = {
            "esquema": ESQUEMA, "proyecto": "P003", "lote": args.lote,
            "creado_utc": datetime.now(timezone.utc).isoformat(),
            "plataforma": perfil, "repositorios": sorted(repos), "politica": POLITICA,
            "linea_base": {"paquetes": antes, "sha256": huella_paquetes(antes)},
            "transaccion": transaccion, "archivos": archivos,
        }
        validar_manifiesto(manifiesto)
        crear_tar(destino, temporal, manifiesto)
    resumen = {"cambiado": True, "estado": "preparado", "lote": args.lote, "archivo": str(destino), "sha256": sha_archivo(destino), "instalar": len(transaccion["instalar"]), "retirar": len(transaccion["retirar"])}
    verificar_archivo(destino, resumen["sha256"], args.lote)
    return resumen


def validar_autorizacion(args) -> None:
    exigir(args.autorizar is True, "Falta --autorizar")
    exigir(args.ambiente in {"dev", "qa"}, "Solo se admite DEV o QA")
    exigir(bool(re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{2,79}", args.cambio)), "Referencia de cambio inválida")
    exigir(bool(SHA_GIT.fullmatch(args.revision)), "Revisión Git de 40 caracteres requerida")
    exigir(bool(re.fullmatch(r"[0-9]+:[A-Za-z0-9][A-Za-z0-9._-]{0,79}", args.snapshot)), "Referencia vmid:snapshot requerida")
    if args.ambiente == "qa":
        exigir(bool(args.aprobacion_dev and args.aprobacion_dev.strip()), "QA requiere la referencia de aprobación de DEV")


def aplicar(args) -> dict:
    validar_autorizacion(args)
    exigir_root()
    ruta = Path(args.archivo)
    proteger_artefacto(ruta)
    manifiesto = verificar_archivo(ruta, args.sha256, args.lote)
    actuales = rpm_instalados()
    estado = estado_baseline(manifiesto, actuales)
    if estado == "aplicado":
        return {
            "cambiado": False, "estado": estado, "lote": args.lote, "sha256": args.sha256,
            "ambiente": args.ambiente, "cambio": args.cambio, "revision": args.revision,
            "snapshot": args.snapshot, "aprobacion_dev": args.aprobacion_dev,
            "huella_rpm": huella_paquetes(actuales),
        }
    exigir(plataforma_actual() == manifiesto["plataforma"], "La plataforma no coincide con la preparación")
    necesidad = sum(f["bytes"] for f in manifiesto["archivos"])
    exigir(shutil.disk_usage(ruta.parent).free > necesidad + 2 * 1024**3, "Espacio insuficiente para extraer el lote y conservar margen")
    with tempfile.TemporaryDirectory(prefix=".p003-aplicar-", dir=ruta.parent) as carpeta:
        temporal = Path(carpeta)
        extraer_archivo(ruta, temporal, manifiesto)
        archivos = [str(temporal / f["ruta"]) for f in manifiesto["archivos"]]
        with nueva_base() as base:
            base.fill_sack(load_system_repo=True, load_available_repos=False)
            paquetes = base.add_remote_rpms(archivos, strict=True)
            exigir(sorted(nevra(p) for p in paquetes) == manifiesto["transaccion"]["instalar"], "Cabeceras RPM distintas al manifiesto")
            verificar_firmas(base, paquetes)
            for paquete in paquetes:
                base.package_install(paquete, strict=True)
            exigir(base.resolve(allow_erasing=False), "No existe una transacción local aplicable")
            exigir(transaccion_resuelta(base) == manifiesto["transaccion"], "La transacción local difiere de la aprobada")
            exigir(rpm_instalados() == actuales, "La RPMDB cambió antes de aplicar")
            transaccion_id = base.do_transaction()
    despues = rpm_instalados()
    exigir(despues == paquetes_esperados(manifiesto), "La transacción terminó con una RPMDB inesperada; revisar evidencia y recuperación")
    return {"cambiado": True, "estado": "aplicado", "lote": args.lote, "sha256": args.sha256, "ambiente": args.ambiente, "cambio": args.cambio, "revision": args.revision, "snapshot": args.snapshot, "aprobacion_dev": args.aprobacion_dev, "transaccion_id": transaccion_id, "huella_rpm": huella_paquetes(despues)}


def consultar(args) -> dict:
    manifiesto = verificar_archivo(Path(args.archivo), args.sha256, args.lote)
    resultado = {"cambiado": False, "estado": "verificado", "lote": manifiesto["lote"], "sha256": args.sha256, "instalar": len(manifiesto["transaccion"]["instalar"]), "retirar": len(manifiesto["transaccion"]["retirar"])}
    if args.accion == "estado":
        actuales = rpm_instalados()
        resultado["estado"] = estado_baseline(manifiesto, actuales)
        resultado["huella_rpm"] = huella_paquetes(actuales)
        if args.requerir_aplicado:
            exigir(resultado["estado"] == "aplicado", "El lote todavía no está aplicado")
        if args.exigir_kernel_actual:
            import rpm
            ts = rpm.TransactionSet()
            versiones = [(str(p["epoch"] or 0), str(p["version"]), str(p["release"]), str(p["arch"])) for p in ts.dbMatch("name", "kernel-core")]
            exigir(bool(versiones), "No se detectó kernel-core; validación de kernel no aplicable")
            version = max(versiones, key=cmp_to_key(lambda a, b: rpm.labelCompare(a[:3], b[:3])))
            esperado = f"{version[1]}-{version[2]}.{version[3]}"
            resultado["kernel_esperado"] = esperado
            resultado["kernel_activo"] = platform.release()
            exigir(platform.release() == esperado, "El kernel activo no es el kernel-core más reciente instalado")
    if args.manifiesto:
        resultado["manifiesto"] = manifiesto
    return resultado


def parser() -> argparse.ArgumentParser:
    cli = argparse.ArgumentParser(description=__doc__)
    acciones = cli.add_subparsers(dest="accion", required=True)
    preparar_cli = acciones.add_parser("preparar", help="Resuelve seguridad y descarga RPMs; no los instala")
    preparar_cli.add_argument("--lote", required=True)
    preparar_cli.add_argument("--repos", required=True, help="IDs de repos separados por comas")
    preparar_cli.add_argument("--salida", required=True)
    preparar_cli.set_defaults(funcion=preparar)
    for accion in ("verificar", "estado", "aplicar"):
        sub = acciones.add_parser(accion)
        sub.add_argument("--archivo", required=True)
        sub.add_argument("--sha256", required=True)
        sub.add_argument("--lote", required=True)
        sub.add_argument("--manifiesto", action="store_true")
        sub.set_defaults(funcion=consultar)
        if accion == "estado":
            sub.add_argument("--requerir-aplicado", action="store_true")
            sub.add_argument("--exigir-kernel-actual", action="store_true")
        if accion == "aplicar":
            sub.add_argument("--autorizar", action="store_true")
            sub.add_argument("--ambiente", required=True, choices=("dev", "qa"))
            sub.add_argument("--cambio", required=True)
            sub.add_argument("--revision", required=True)
            sub.add_argument("--snapshot", required=True)
            sub.add_argument("--aprobacion-dev", default="")
            sub.set_defaults(funcion=aplicar)
    return cli


def main() -> int:
    args = parser().parse_args()
    try:
        with redirect_stdout(sys.stderr):
            resultado = args.funcion(args)
        print(json.dumps(resultado, sort_keys=True))
        return 0
    except Exception as exc:
        print(json.dumps({"estado": "fallo", "cambios_instalados": "verificar" if args.accion == "aplicar" else "no_solicitados", "error": str(exc)}), file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
