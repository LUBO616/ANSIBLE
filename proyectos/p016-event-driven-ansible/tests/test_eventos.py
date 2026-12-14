import importlib.util
from pathlib import Path
import tempfile
import unittest
S = importlib.util.spec_from_file_location("eventos", Path(__file__).parents[1] / "fuentes/eventos_locales.py")
M = importlib.util.module_from_spec(S)
S.loader.exec_module(M)
class TestEventos(unittest.TestCase):
    def setUp(self):
        self.key = b"clave-sintetica-de-pruebas-32bytes"
        self.evento = {"id":"00000000-0000-4000-8000-000000000001", "instante":1000,
                       "tipo":"servicio_inactivo", "entorno":"dev", "servicio":"lab-web.service"}
    def test_firma_valida(self):
        self.assertEqual(M.validar(M.firmar(self.evento, self.key), self.key, 1001), self.evento)
    def test_rechaza_alteracion(self):
        sobre=M.firmar(self.evento,self.key)
        sobre["evento"]["entorno"]="qa"
        with self.assertRaises(ValueError):
            M.validar(sobre,self.key,1001)
    def test_rechaza_evento_vencido(self):
        with self.assertRaises(ValueError):
            M.validar(M.firmar(self.evento,self.key),self.key,1400)
    def test_deduplicacion_persistente(self):
        with tempfile.TemporaryDirectory() as d:
            ruta=Path(d)/"estado.sqlite"
            db=M.abrir_estado(ruta)
            self.assertTrue(M.aceptar(db,self.evento))
            db.close()
            db=M.abrir_estado(ruta)
            self.assertFalse(M.aceptar(db,self.evento))
            db.close()
    def test_rechaza_servicio_no_permitido(self):
        self.evento["servicio"]="sshd.service"
        with self.assertRaises(ValueError):
            M.validar(M.firmar(self.evento,self.key),self.key,1001)
if __name__ == "__main__":
    unittest.main()
