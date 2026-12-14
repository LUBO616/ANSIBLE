"""Pruebas offline con RPM sintéticos; nunca consultan repos ni modifican RPMDB."""

from __future__ import annotations

import argparse
import copy
import hashlib
import importlib.util
import io
import json
from pathlib import Path
import tarfile
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import MagicMock, patch


RUTA = Path(__file__).resolve().parents[1] / "herramientas" / "lote.py"
SPEC = importlib.util.spec_from_file_location("p003_lote", RUTA)
lote = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(lote)
RPM_SINTETICO = b"CONTENIDO SINTETICO DE PRUEBA; NO ES UN RPM INSTALABLE\n"
ANTES = ["demo-0:1.0-1.el10.x86_64", "kernel-core-0:6.12.0-1.el10.x86_64"]
NUEVO = "demo-0:1.1-1.el10.x86_64"


def manifiesto_ejemplo():
    return {
        "esquema": 1,
        "proyecto": "P003",
        "lote": "P003-PRUEBA",
        "creado_utc": "2026-12-14T00:00:00+00:00",
        "plataforma": {"id": "rocky", "version": "10.2", "arquitectura": "x86_64"},
        "repositorios": ["appstream", "baseos"],
        "politica": copy.deepcopy(lote.POLITICA),
        "linea_base": {"paquetes": ANTES.copy(), "sha256": lote.huella_paquetes(ANTES)},
        "transaccion": {"instalar": [NUEVO], "retirar": [ANTES[0]]},
        "archivos": [{
            "ruta": "rpms/0000-demo-1.1-1.el10.x86_64.rpm", "nevra": NUEVO,
            "sha256": hashlib.sha256(RPM_SINTETICO).hexdigest(), "bytes": len(RPM_SINTETICO),
            "repositorio": "baseos",
        }],
    }


def crear_fixture(carpeta, manifiesto=None, contenido=RPM_SINTETICO, extra=None):
    ruta = Path(carpeta) / "lote.tar.gz"
    manifiesto = manifiesto if manifiesto is not None else manifiesto_ejemplo()
    with tarfile.open(ruta, "w:gz") as tar:
        archivos = {"manifiesto.json": json.dumps(manifiesto).encode(), "rpms/0000-demo-1.1-1.el10.x86_64.rpm": contenido}
        if extra:
            archivos.update(extra)
        for nombre, datos in archivos.items():
            info = tarfile.TarInfo(nombre)
            info.size = len(datos)
            tar.addfile(info, io.BytesIO(datos))
    return ruta, lote.sha_archivo(ruta)


def argumentos(**cambios):
    valores = {
        "autorizar": True, "ambiente": "dev", "cambio": "CHG-PRUEBA",
        "revision": "a" * 40, "snapshot": "110:p003-base-prueba", "aprobacion_dev": "",
        "archivo": "/inexistente/lote.tar.gz", "sha256": "b" * 64, "lote": "P003-PRUEBA",
    }
    valores.update(cambios)
    return argparse.Namespace(**valores)


class PruebasManifiesto(unittest.TestCase):
    def test_manifiesto_valido_y_resultado_exacto(self):
        m = lote.validar_manifiesto(manifiesto_ejemplo())
        self.assertEqual(lote.paquetes_esperados(m), sorted([NUEVO, ANTES[1]]))

    def test_no_confundir_booleano_con_version_de_esquema(self):
        m = manifiesto_ejemplo()
        m["esquema"] = True
        with self.assertRaises(lote.ErrorLote):
            lote.validar_manifiesto(m)

    def test_politica_rechaza_desactivar_firma(self):
        m = manifiesto_ejemplo()
        m["politica"]["gpgcheck"] = False
        with self.assertRaises(lote.ErrorLote):
            lote.validar_manifiesto(m)

    def test_politica_rechaza_enteros_como_booleanos(self):
        m = manifiesto_ejemplo()
        m["politica"]["gpgcheck"] = 1
        with self.assertRaises(lote.ErrorLote):
            lote.validar_manifiesto(m)

    def test_rechaza_nevra_duplicada(self):
        m = manifiesto_ejemplo()
        m["transaccion"]["instalar"].append(NUEVO)
        with self.assertRaises(lote.ErrorLote):
            lote.validar_manifiesto(m)

    def test_rechaza_transaccion_incompleta(self):
        m = manifiesto_ejemplo()
        m["archivos"] = []
        with self.assertRaises(lote.ErrorLote):
            lote.validar_manifiesto(m)

    def test_rechaza_borrado_fuera_de_linea_base(self):
        m = manifiesto_ejemplo()
        m["transaccion"]["retirar"] = ["inexistente-0:1.0-1.el10.x86_64"]
        with self.assertRaises(lote.ErrorLote):
            lote.validar_manifiesto(m)

    def test_rechaza_linea_base_alterada(self):
        m = manifiesto_ejemplo()
        m["linea_base"]["sha256"] = "0" * 64
        with self.assertRaises(lote.ErrorLote):
            lote.validar_manifiesto(m)

    def test_json_duplicado_no_es_ambiguo(self):
        with self.assertRaises(lote.ErrorLote):
            lote.leer_json(b'{"esquema": 1, "esquema": 2}')

    def test_baseline_solo_admite_base_o_convergencia_exacta(self):
        m = manifiesto_ejemplo()
        self.assertEqual(lote.estado_baseline(m, ANTES), "linea_base")
        self.assertEqual(lote.estado_baseline(m, lote.paquetes_esperados(m)), "aplicado")
        with self.assertRaises(lote.ErrorLote):
            lote.estado_baseline(m, sorted(ANTES + ["adicional-0:1-1.noarch"]))


class PruebasClavesGPG(unittest.TestCase):
    CLAVE = "gpg-pubkey-0:6fedfc85-682ae1a9.(none)"
    OTRA_CLAVE = "gpg-pubkey-0:1234abcd-682ae1a9.(none)"

    def manifiesto_con_clave(self):
        m = manifiesto_ejemplo()
        paquetes = sorted(ANTES + [self.CLAVE])
        m["linea_base"] = {"paquetes": paquetes, "sha256": lote.huella_paquetes(paquetes)}
        return m

    def test_rpmdb_admite_clave_sin_arquitectura(self):
        paquetes = sorted(ANTES + [self.CLAVE])
        with patch.object(lote, "ejecutar", return_value="\n".join(reversed(paquetes)) + "\n") as consulta:
            self.assertEqual(lote.rpm_instalados(), paquetes)
        consulta.assert_called_once_with(["/usr/bin/rpm", "-qa", "--qf", lote.FORMATO_RPM])

    def test_manifiesto_conserva_clave_en_resultado_y_huella(self):
        m = self.manifiesto_con_clave()
        self.assertEqual(lote.validar_manifiesto(m), m)
        self.assertEqual(lote.paquetes_esperados(m), sorted([NUEVO, ANTES[1], self.CLAVE]))
        self.assertNotEqual(m["linea_base"]["sha256"], lote.huella_paquetes(ANTES))

    def test_cambio_de_clave_detectado_como_desviacion(self):
        m = self.manifiesto_con_clave()
        self.assertEqual(lote.estado_baseline(m, m["linea_base"]["paquetes"]), "linea_base")
        self.assertEqual(lote.estado_baseline(m, lote.paquetes_esperados(m)), "aplicado")
        for paquetes in (ANTES, sorted(ANTES + [self.OTRA_CLAVE]), sorted(ANTES + [self.CLAVE, self.OTRA_CLAVE])):
            with self.subTest(paquetes=paquetes), self.assertRaises(lote.ErrorLote):
                lote.estado_baseline(m, paquetes)

    def test_clave_rechazada_en_instalacion(self):
        for clave in (self.CLAVE, self.CLAVE.replace(".(none)", ".noarch")):
            m = manifiesto_ejemplo()
            m["transaccion"]["instalar"] = sorted([NUEVO, clave])
            with self.subTest(clave=clave), self.assertRaisesRegex(lote.ErrorLote, "clave GPG no admitida"):
                lote.validar_manifiesto(m)

    def test_clave_rechazada_en_retiro(self):
        m = self.manifiesto_con_clave()
        m["transaccion"]["retirar"] = sorted([ANTES[0], self.CLAVE])
        with self.assertRaisesRegex(lote.ErrorLote, "clave GPG no admitida"):
            lote.validar_manifiesto(m)

    def test_registros_gpg_invalidos_rechazados(self):
        for clave in (self.CLAVE.replace("-0:", "-1:"), self.CLAVE.replace("6fedfc85", "abcdefg0"), self.CLAVE.replace("682ae1a9", "123"), self.CLAVE.replace(".(none)", ".noarch")):
            with self.subTest(clave=clave), self.assertRaises(lote.ErrorLote):
                lote.validar_nevras([clave], "RPMDB", admitir_claves_gpg=True)

    def test_excepcion_no_se_extiende_a_paquetes_normales(self):
        with self.assertRaises(lote.ErrorLote):
            lote.validar_nevras(["demo-0:1-1.(none)"], "RPMDB", admitir_claves_gpg=True)
        paquete = "gpg-pubkey-tools-0:1-1.noarch"
        self.assertEqual(lote.validar_nevras([paquete], "instalar"), [paquete])

    def test_clave_duplicada_o_desordenada_rechazada(self):
        for paquetes in ([self.CLAVE, self.CLAVE], [self.CLAVE, ANTES[0]]):
            with self.subTest(paquetes=paquetes), self.assertRaises(lote.ErrorLote):
                lote.validar_nevras(paquetes, "RPMDB", admitir_claves_gpg=True)

    def test_archivo_con_clave_en_linea_base_verificable(self):
        m = self.manifiesto_con_clave()
        with tempfile.TemporaryDirectory() as carpeta:
            ruta, sha = crear_fixture(carpeta, manifiesto=m)
            verificado = lote.verificar_archivo(ruta, sha, m["lote"])
        self.assertIn(self.CLAVE, verificado["linea_base"]["paquetes"])

    def test_resolvedor_rechaza_claves_en_ambos_sentidos(self):
        import sys

        dnf = SimpleNamespace(transaction=SimpleNamespace(PKG_DOWNGRADE=1, PKG_DOWNGRADED=2, PKG_REINSTALL=3, PKG_REINSTALLED=4))
        clave = SimpleNamespace(name="gpg-pubkey", epoch=0, version="6fedfc85", release="682ae1a9", arch="(none)")
        for campo in ("install_set", "remove_set"):
            base = MagicMock()
            base.transaction.install_set = []
            base.transaction.remove_set = []
            setattr(base.transaction, campo, [clave])
            with self.subTest(campo=campo), patch.dict(sys.modules, {"dnf": dnf, "dnf.transaction": dnf.transaction}), self.assertRaisesRegex(lote.ErrorLote, "clave GPG no admitida"):
                lote.transaccion_resuelta(base)


class PruebasArchivo(unittest.TestCase):
    def test_lote_integro(self):
        with tempfile.TemporaryDirectory() as carpeta:
            ruta, sha = crear_fixture(carpeta)
            self.assertEqual(lote.verificar_archivo(ruta, sha, "P003-PRUEBA")["lote"], "P003-PRUEBA")

    def test_hash_aprobado_incorrecto(self):
        with tempfile.TemporaryDirectory() as carpeta:
            ruta, _ = crear_fixture(carpeta)
            with self.assertRaises(lote.ErrorLote):
                lote.verificar_archivo(ruta, "0" * 64)

    def test_identificador_diferente(self):
        with tempfile.TemporaryDirectory() as carpeta:
            ruta, sha = crear_fixture(carpeta)
            with self.assertRaises(lote.ErrorLote):
                lote.verificar_archivo(ruta, sha, "P003-OTRO")

    def test_rpm_alterado_aun_con_hash_externo_actualizado(self):
        with tempfile.TemporaryDirectory() as carpeta:
            ruta, sha = crear_fixture(carpeta, contenido=b"X" * len(RPM_SINTETICO))
            with self.assertRaises(lote.ErrorLote):
                lote.verificar_archivo(ruta, sha)

    def test_archivo_adicional_y_path_traversal(self):
        for nombre in ("extra.txt", "../../escape.rpm", "/tmp/escape.rpm"):
            with self.subTest(nombre=nombre), tempfile.TemporaryDirectory() as carpeta:
                ruta, sha = crear_fixture(carpeta, extra={nombre: b"no permitido"})
                with self.assertRaises(lote.ErrorLote):
                    lote.verificar_archivo(ruta, sha)

    def test_enlace_simbolico_rechazado(self):
        with tempfile.TemporaryDirectory() as carpeta:
            ruta = Path(carpeta) / "malicioso.tar.gz"
            with tarfile.open(ruta, "w:gz") as tar:
                info = tarfile.TarInfo("manifiesto.json")
                info.type = tarfile.SYMTYPE
                info.linkname = "/etc/passwd"
                tar.addfile(info)
            with self.assertRaises(lote.ErrorLote):
                lote.verificar_archivo(ruta, lote.sha_archivo(ruta))

    def test_extraccion_conserva_bytes_verificados(self):
        with tempfile.TemporaryDirectory() as carpeta:
            ruta, sha = crear_fixture(carpeta)
            m = lote.verificar_archivo(ruta, sha)
            destino = Path(carpeta) / "salida"
            destino.mkdir()
            lote.extraer_archivo(ruta, destino, m)
            self.assertEqual((destino / m["archivos"][0]["ruta"]).read_bytes(), RPM_SINTETICO)


class PruebasGuardas(unittest.TestCase):
    def test_sin_autorizacion_no_consulta_sistema(self):
        with patch.object(lote, "rpm_instalados") as consulta:
            with self.assertRaises(lote.ErrorLote):
                lote.aplicar(argumentos(autorizar=False))
            consulta.assert_not_called()

    def test_cadena_true_no_es_autorizacion(self):
        with self.assertRaises(lote.ErrorLote):
            lote.validar_autorizacion(argumentos(autorizar="true"))

    def test_qa_requiere_aprobacion_dev(self):
        with self.assertRaises(lote.ErrorLote):
            lote.validar_autorizacion(argumentos(ambiente="qa"))
        lote.validar_autorizacion(argumentos(ambiente="qa", aprobacion_dev="CHG-PRUEBA:DEV:APROBADO"))

    def test_rechaza_produccion_y_revision_movil(self):
        for valores in ({"ambiente": "prod"}, {"revision": "main"}, {"snapshot": "ninguno"}):
            with self.subTest(valores=valores), self.assertRaises(lote.ErrorLote):
                lote.validar_autorizacion(argumentos(**valores))

    def test_firma_fallida_detiene_el_proceso(self):
        class Paquete:
            name, epoch, version, release, arch = "demo", 0, "1.1", "1.el10", "x86_64"

        class Base:
            @staticmethod
            def package_signature_check(paquete):
                return 2, "Firma sintética inválida"

        with self.assertRaises(lote.ErrorLote):
            lote.verificar_firmas(Base(), [Paquete()])

    def test_lote_ya_aplicado_no_abre_dnf(self):
        m = manifiesto_ejemplo()
        with patch.object(lote, "exigir_root"), patch.object(lote, "proteger_artefacto"), patch.object(lote, "verificar_archivo", return_value=m), patch.object(lote, "rpm_instalados", return_value=lote.paquetes_esperados(m)), patch.object(lote, "nueva_base") as dnf:
            resultado = lote.aplicar(argumentos())
        self.assertFalse(resultado["cambiado"])
        self.assertEqual(resultado["revision"], "a" * 40)
        self.assertEqual(resultado["ambiente"], "dev")
        self.assertEqual(resultado["cambio"], "CHG-PRUEBA")
        dnf.assert_not_called()

    def test_drift_detiene_antes_de_resolver(self):
        m = manifiesto_ejemplo()
        with patch.object(lote, "exigir_root"), patch.object(lote, "proteger_artefacto"), patch.object(lote, "verificar_archivo", return_value=m), patch.object(lote, "rpm_instalados", return_value=["ajeno-0:1-1.noarch"]), patch.object(lote, "nueva_base") as dnf:
            with self.assertRaises(lote.ErrorLote):
                lote.aplicar(argumentos())
        dnf.assert_not_called()

    def test_resolucion_distinta_no_ejecuta_y_no_carga_repos(self):
        m = manifiesto_ejemplo()
        paquete = SimpleNamespace(name="demo", epoch=0, version="1.1", release="1.el10", arch="x86_64")
        base = MagicMock()
        base.__enter__.return_value = base
        base.add_remote_rpms.return_value = [paquete]
        base.package_signature_check.return_value = (0, "")
        base.resolve.return_value = True
        with tempfile.TemporaryDirectory() as carpeta:
            ruta, sha = crear_fixture(carpeta)
            with patch.object(lote, "exigir_root"), patch.object(lote, "proteger_artefacto"), patch.object(lote, "plataforma_actual", return_value=m["plataforma"]), patch.object(lote, "rpm_instalados", return_value=ANTES), patch.object(lote, "nueva_base", return_value=base), patch.object(lote, "transaccion_resuelta", return_value={"instalar": [NUEVO], "retirar": []}), patch.object(lote.shutil, "disk_usage", return_value=SimpleNamespace(free=100 * 1024**3)):
                with self.assertRaises(lote.ErrorLote):
                    lote.aplicar(argumentos(archivo=str(ruta), sha256=sha))
        base.fill_sack.assert_called_once_with(load_system_repo=True, load_available_repos=False)
        base.read_all_repos.assert_not_called()
        base.resolve.assert_called_once_with(allow_erasing=False)
        base.do_transaction.assert_not_called()

    def test_cambio_concurrente_rpmdb_detiene_antes_de_transaccion(self):
        m = manifiesto_ejemplo()
        paquete = SimpleNamespace(name="demo", epoch=0, version="1.1", release="1.el10", arch="x86_64")
        base = MagicMock()
        base.__enter__.return_value = base
        base.add_remote_rpms.return_value = [paquete]
        base.package_signature_check.return_value = (0, "")
        base.resolve.return_value = True
        with tempfile.TemporaryDirectory() as carpeta:
            ruta, sha = crear_fixture(carpeta)
            with patch.object(lote, "exigir_root"), patch.object(lote, "proteger_artefacto"), patch.object(lote, "plataforma_actual", return_value=m["plataforma"]), patch.object(lote, "rpm_instalados", side_effect=[ANTES, ["ajeno-0:1-1.noarch"]]), patch.object(lote, "nueva_base", return_value=base), patch.object(lote, "transaccion_resuelta", return_value=m["transaccion"]), patch.object(lote.shutil, "disk_usage", return_value=SimpleNamespace(free=100 * 1024**3)):
                with self.assertRaises(lote.ErrorLote):
                    lote.aplicar(argumentos(archivo=str(ruta), sha256=sha))
        base.do_transaction.assert_not_called()


if __name__ == "__main__":
    unittest.main()
