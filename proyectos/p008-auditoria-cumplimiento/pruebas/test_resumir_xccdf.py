"""Pruebas con evidencias sintéticas; no representan un escaneo de laboratorio."""
from pathlib import Path
import importlib.util
import unittest

RUTA = Path(__file__).resolve().parents[1] / "herramientas" / "resumir_xccdf.py"
SPEC = importlib.util.spec_from_file_location("resumir_xccdf", RUTA)
MOD = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MOD)


def documento(resultados, namespace="http://checklists.nist.gov/xccdf/1.2"):
    reglas = "".join(f'<rule-result idref="r{i}"><result>{r}</result></rule-result>' for i, r in enumerate(resultados))
    return f'<Benchmark xmlns="{namespace}"><TestResult id="sintetico">{reglas}</TestResult></Benchmark>'


class XccdfTests(unittest.TestCase):
    def test_distingue_fallas_errores_y_exclusiones(self):
        result = MOD.resumir(documento(["pass", "fail", "error", "notapplicable", "notselected"]))
        self.assertEqual(result["reglas_evaluadas_y_excluidas"], 5)
        self.assertEqual(result["hallazgos_fail"], 1)
        self.assertEqual(result["errores_y_desconocidos"], 1)
        self.assertFalse(result["certificacion_de_cumplimiento"])

    def test_namespace_11(self):
        self.assertEqual(MOD.resumir(documento(["pass"], "http://checklists.nist.gov/xccdf/1.1"))["conteo_por_resultado"], {"pass": 1})

    def test_rechaza_resultado_desconocido(self):
        with self.assertRaises(ValueError):
            MOD.resumir(documento(["aprobado"]))

    def test_rechaza_vacio(self):
        with self.assertRaises(ValueError):
            MOD.resumir(documento([]))

    def test_requiere_seleccion_si_hay_varias_evaluaciones(self):
        xml = '<Benchmark><TestResult id="a"><rule-result idref="r"><result>pass</result></rule-result></TestResult><TestResult id="b"><rule-result idref="r"><result>fail</result></rule-result></TestResult></Benchmark>'
        with self.assertRaises(ValueError):
            MOD.resumir(xml)
        self.assertEqual(MOD.resumir(xml, "b")["hallazgos_fail"], 1)

    def test_rechaza_entidades(self):
        with self.assertRaises(ValueError):
            MOD.resumir('<!DOCTYPE x [<!ENTITY y "z">]>' + documento(["pass"]))

    def test_rechaza_regla_duplicada(self):
        xml = '<TestResult id="a"><rule-result idref="r"><result>pass</result></rule-result><rule-result idref="r"><result>fail</result></rule-result></TestResult>'
        with self.assertRaises(ValueError):
            MOD.resumir(xml)


if __name__ == "__main__":
    unittest.main()
