import hashlib
import importlib.util
from pathlib import Path
import tempfile
import unittest
S=importlib.util.spec_from_file_location("promocion",Path(__file__).parents[1]/"herramientas/promocion.py")
M=importlib.util.module_from_spec(S);S.loader.exec_module(M)
class TestPromocion(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.lote=Path(self.tmp.name)/"lote.tar.gz"
        self.lote.write_bytes(b"artefacto sintetico para verificar integridad")
        self.hash=hashlib.sha256(self.lote.read_bytes()).hexdigest()
        self.key=b"clave-sintetica-de-pruebas-32bytes"
        self.d={"esquema":1,"id_aprobacion":"APROB-001","id_cambio":"TEST-001","aprobador":"operador-prueba",
         "revision":"a"*40,"lote_id":"P003-prueba","lote_sha256":self.hash,"job_dev_aplicar":7,
         "job_dev_postcheck":8,"inventario_dev":2,"plantilla_qa":9,"inventario_qa":4,"proyecto":3,
         "emitida":1000,"vigente_hasta":2000,"evidencia_observabilidad":"EVIDENCIA-SINTETICA"}
        self.cfg={"esquema":1,"plantilla":9,"inventario":4,"proyecto":3,
         "playbook":"proyectos/p003-parcheo-seguridad/playbooks/02-parcheo-seguridad.yml",
         "revision":"a"*40,"ambiente":"qa","limite":"qa01.lab","id_cambio":"TEST-001",
         "parametros":{"p003_lote_id":"P003-prueba","p003_lote_sha256":self.hash,
          "p003_lote_archivo":"/var/lib/p003/artefactos/P003-prueba.tar.gz",
          "p003_snapshot_previo":"111:base","aprobacion_dev":"APROB-001"}}
    def tearDown(self):
        self.tmp.cleanup()
    def test_aprobacion_valida(self):
        sobre=M.firmar(self.d,self.key,1001)
        self.assertEqual(M.comprobar(sobre,self.cfg,self.lote,self.key,1001)["id_aprobacion"],"APROB-001")
    def test_alteracion_rechazada(self):
        sobre=M.firmar(self.d,self.key,1001)
        sobre["aprobacion"]["inventario_qa"]=99
        with self.assertRaises(ValueError):
            M.comprobar(sobre,self.cfg,self.lote,self.key,1001)
    def test_lote_distinto_rechazado(self):
        sobre=M.firmar(self.d,self.key,1001)
        self.lote.write_bytes(b"otro artefacto")
        with self.assertRaises(ValueError):
            M.comprobar(sobre,self.cfg,self.lote,self.key,1001)
    def test_aprobacion_vencida(self):
        sobre=M.firmar(self.d,self.key,1001)
        with self.assertRaises(ValueError):
            M.comprobar(sobre,self.cfg,self.lote,self.key,3000)
    def test_destino_distinto_rechazado(self):
        sobre=M.firmar(self.d,self.key,1001)
        self.cfg["inventario"]=99
        with self.assertRaises(ValueError):
            M.comprobar(sobre,self.cfg,self.lote,self.key,1001)
    def test_dev_fallido_rechazado(self):
        class Cliente:
            def llamar(self,*args):
                return {"status":"failed"}
        with self.assertRaises(ValueError):
            M.verificar_dev(Cliente(),self.d)
    def cliente_dev(self,sin_hosts=False,sin_artifact=False,huella_distinta=False,kernel=False):
        datos=self.d
        class Cliente:
            def llamar(self,metodo,ruta):
                if "job_host_summaries" in ruta:
                    if sin_hosts:
                        return {"count":0,"results":[]}
                    return {"count":1,"results":[{"host_name":"dev01.lab","failed":False,
                        "ok":12,"processed":1,"dark":0,"failures":0,"ignored":0,"rescued":0}]}
                post="/jobs/8/" in ruta
                etapa="postcheck" if post else "aplicacion"
                ev={"etapa":etapa,"ambiente":"dev","id_cambio":datos["id_cambio"],
                    "revision":datos["revision"],"lote":datos["lote_id"],"sha256":datos["lote_sha256"],
                    "host":"dev01.lab","huella_rpm":("d" if huella_distinta and post else "c")*64}
                if post:
                    ev["kernel_validado"]=not kernel
                return {"status":"successful","scm_revision":datos["revision"],"project":3,
                    "inventory":2,"limit":"dev01.lab",
                    "playbook":"proyectos/p003-parcheo-seguridad/playbooks/"+("04-postcheck.yml" if post else "02-parcheo-seguridad.yml"),
                    "extra_vars":{"ambiente":"dev","id_cambio":datos["id_cambio"],
                      "revision_esperada":datos["revision"],"p003_lote_sha256":datos["lote_sha256"],
                      "p003_lote_id":datos["lote_id"],"p003_exigir_kernel_actual":not kernel},
                    "started":"2026-12-14T11:00:00Z" if post else "2026-12-14T10:00:00Z",
                    "finished":"2026-12-14T11:01:00Z" if post else "2026-12-14T10:30:00Z",
                    "artifacts":{} if sin_artifact else {"p003_evidencia":ev}}
        return Cliente()
    def test_dev_con_evidencia_completa_de_contrato(self):
        self.assertTrue(M.verificar_dev(self.cliente_dev(),self.d)["dev_verificado"])
    def test_dev_successful_sin_hosts_rechazado(self):
        with self.assertRaises(ValueError):
            M.verificar_dev(self.cliente_dev(sin_hosts=True),self.d)
    def test_dev_successful_sin_artifact_rechazado(self):
        with self.assertRaises(ValueError):
            M.verificar_dev(self.cliente_dev(sin_artifact=True),self.d)
    def test_huella_rpm_distinta_rechazada(self):
        with self.assertRaises(ValueError):
            M.verificar_dev(self.cliente_dev(huella_distinta=True),self.d)
    def test_kernel_no_validado_rechazado(self):
        with self.assertRaises(ValueError):
            M.verificar_dev(self.cliente_dev(kernel=True),self.d)
if __name__=="__main__":
    unittest.main()
