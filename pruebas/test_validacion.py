"""Regresiones de los controles que impiden publicar contenido ambiguo."""
import importlib.util
from pathlib import Path
import tempfile
import unittest

import yaml

RUTA = Path(__file__).resolve().parents[1] / "herramientas/validar_repositorio.py"
SPEC = importlib.util.spec_from_file_location("validacion", RUTA)
MODULO = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULO)


class ValidacionTests(unittest.TestCase):
    def test_rechaza_sobrescritura_yaml(self):
        with self.assertRaisesRegex(ValueError, "duplicada"):
            yaml.load("autorizar_cambios: false\nautorizar_cambios: true", Loader=MODULO.CargadorUnico)

    def test_diferencia_booleano_y_cadena(self):
        valores = yaml.load('a: false\nb: "false"', Loader=MODULO.CargadorUnico)
        self.assertIs(valores["a"], False)
        self.assertIsInstance(valores["b"], str)

    def test_referencia_local_y_escape(self):
        with tempfile.TemporaryDirectory() as temporal:
            raiz = Path(temporal)
            fuente = raiz / "README.md"
            (raiz / "valido.md").write_text("# Documento")
            self.assertEqual(MODULO.revisar_enlaces(fuente, "[V](valido.md)", raiz), [])
            self.assertEqual(len(MODULO.revisar_enlaces(fuente, "[X](falta.md)", raiz)), 1)
            self.assertEqual(len(MODULO.revisar_enlaces(fuente, "[X](../fuera.md)", raiz)), 1)

    def test_no_interpreta_codigo_como_enlace(self):
        texto = "```markdown\n[Ejemplo](ruta-ilustrativa.md)\n```"
        self.assertEqual(MODULO.revisar_enlaces(RUTA, texto), [])


if __name__ == "__main__":
    unittest.main()
