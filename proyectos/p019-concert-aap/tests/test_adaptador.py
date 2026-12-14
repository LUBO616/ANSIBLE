import importlib.util
from pathlib import Path
import unittest
S=importlib.util.spec_from_file_location("adaptador",Path(__file__).parents[1]/"herramientas/preparar_solicitud.py")
M=importlib.util.module_from_spec(S);S.loader.exec_module(M)
class TestAdaptador(unittest.TestCase):
    def setUp(self):
        self.entrada={"id_evento":"00000000-0000-4000-8000-000000000001","id_cambio":"TEST-001",
          "ambiente":"dev","revision":"a"*40,"lote_id":"P003-prueba","lote_sha256":"b"*64,
          "snapshot_previo":"110:base","aprobacion_dev":""}
        self.mapa={"esquema":1,"revision_aprobada":"a"*40,
          "ambientes":{"dev":{"plantilla":7,"inventario":2,"proyecto":3},
                       "qa":{"plantilla":8,"inventario":4,"proyecto":3}}}
    def test_mapa_decide_ids(self):
        r=M.transformar(self.entrada,self.mapa)
        self.assertEqual(r["plantilla"],7)
        self.assertEqual(r["limite"],"dev01.lab")
    def test_no_acepta_id_inyectado(self):
        self.entrada["plantilla"]=999
        with self.assertRaises(ValueError):
            M.transformar(self.entrada,self.mapa)
    def test_no_promueve_sin_aprobacion(self):
        self.entrada["ambiente"]="qa"
        with self.assertRaises(ValueError):
            M.transformar(self.entrada,self.mapa)
    def test_revision_no_aprobada(self):
        self.entrada["revision"]="c"*40
        with self.assertRaises(ValueError):
            M.transformar(self.entrada,self.mapa)
if __name__=="__main__":
    unittest.main()
