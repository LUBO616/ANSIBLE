"""Pruebas con archivos temporales, sin acceso a datos del sistema."""
import importlib.util
from pathlib import Path
import tempfile
import io
import json
import tarfile
from unittest.mock import patch
import unittest
S = importlib.util.spec_from_file_location("respaldo", Path(__file__).parents[1] / "herramientas/respaldo.py")
M = importlib.util.module_from_spec(S)
S.loader.exec_module(M)

class TestRespaldo(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.base = Path(self.tmp.name)
        self.origen = self.base / "origen"
        self.origen.mkdir()
        (self.origen / "documento.txt").write_text("contenido de prueba")
        self.destino = self.base / "copias"
    def tearDown(self):
        self.tmp.cleanup()
    def test_crear_verificar_y_recuperar(self):
        resultado = M.crear([self.origen], self.destino, True)
        self.assertEqual(len(M.verificar(resultado["archivo"])["archivos"]), 1)
        nuevo = self.base / "recuperado"
        M.recuperar(resultado["archivo"], nuevo, True)
        self.assertEqual((nuevo / str(self.origen).lstrip("/") / "documento.txt").read_text(), "contenido de prueba")
    def test_sin_autorizacion_no_crea(self):
        with self.assertRaises(ValueError):
            M.crear([self.origen], self.destino)
        self.assertFalse(self.destino.exists())
    def test_rechaza_enlace_simbolico(self):
        (self.origen / "enlace").symlink_to(self.origen / "documento.txt")
        with self.assertRaises(ValueError):
            M.listar([self.origen], self.destino)
    def test_rechaza_destino_dentro_de_origen(self):
        with self.assertRaises(ValueError):
            M.listar([self.origen], self.origen / "copias")
    def test_detecta_manipulacion(self):
        resultado = M.crear([self.origen], self.destino, True)
        Path(resultado["archivo"]).write_bytes(b"alterado")
        with self.assertRaises(ValueError):
            M.verificar(resultado["archivo"])
    def test_recuperacion_no_sobrescribe(self):
        resultado = M.crear([self.origen], self.destino, True)
        with self.assertRaises(ValueError):
            M.recuperar(resultado["archivo"], self.origen, True)
    def test_detecta_sustitucion_durante_recuperacion(self):
        resultado = M.crear([self.origen], self.destino, True)
        verificar_original = M.verificar
        def verificar_y_sustituir(archivo):
            manifiesto = verificar_original(archivo)
            with tarfile.open(archivo, "w:gz") as tar:
                r = manifiesto["archivos"][0]
                info = tarfile.TarInfo(r["ruta"])
                datos = b"X" * r["size"]
                info.size = len(datos)
                tar.addfile(info, io.BytesIO(datos))
                meta = json.dumps(manifiesto).encode()
                info = tarfile.TarInfo("MANIFIESTO.json")
                info.size = len(meta)
                tar.addfile(info, io.BytesIO(meta))
            return manifiesto
        with patch.object(M, "verificar", side_effect=verificar_y_sustituir):
            with self.assertRaises(ValueError):
                M.recuperar(resultado["archivo"], self.base / "recuperado", True)
if __name__ == "__main__":
    unittest.main()
