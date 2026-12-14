"""Contratos de lanzamiento con transporte simulado; no conecta con AAP."""
import importlib.util
from pathlib import Path
import tempfile
import unittest
S=importlib.util.spec_from_file_location("aap_api",Path(__file__).parents[1]/"herramientas/aap_api.py")
M=importlib.util.module_from_spec(S)
S.loader.exec_module(M)
REV="a"*40
def config():
    return {"esquema":1,"plantilla":7,"inventario":2,"proyecto":3,
      "playbook":"proyectos/p017-cicd-aap/playbooks/ejemplo-versionado.yml",
      "revision":REV,"ambiente":"dev","limite":"dev01.lab","id_cambio":"TEST-001","parametros":{}}
class Simulado:
    def __init__(self,revision=REV):
        self.calls=[]
        self.revision=revision
    def llamar(self,metodo,ruta,cuerpo=None):
        self.calls.append((metodo,ruta,cuerpo))
        if metodo=="POST":
            return {"job":99,"ignored_fields":{}}
        if "/projects/" in ruta:
            return {"scm_type":"git","scm_branch":self.revision,"scm_revision":self.revision,"scm_update_on_launch":False}
        if "/inventories/" in ruta:
            return {"count":1,"results":[{"name":"dev01.lab","enabled":True}]}
        if ruta.endswith("/launch/"):
            return {"passwords_needed_to_start":[],"variables_needed_to_start":[]}
        return {"project":3,"inventory":2,"playbook":config()["playbook"],"ask_limit_on_launch":True,
                "ask_variables_on_launch":True,"job_type":"run","job_slice_count":1,"allow_simultaneous":False}
class TestAAP(unittest.TestCase):
    def test_rechaza_http(self):
        with self.assertRaises(ValueError):
            M.Cliente("http://example.test","token-sintetico")
    def test_rechaza_autorizacion_ausente(self):
        cliente=Simulado()
        with self.assertRaises(ValueError):
            M.lanzar(cliente,config())
        self.assertEqual(cliente.calls,[])
    def test_revision_incorrecta_no_lanza(self):
        cliente=Simulado("b"*40)
        with self.assertRaises(ValueError):
            M.inspeccionar(cliente,config())
        self.assertFalse(any(c[0]=="POST" for c in cliente.calls))
    def test_limite_no_admite_patrones(self):
        c=config();c["limite"]="all"
        with self.assertRaises(ValueError):
            M.validar_config(c)
    def test_rechaza_vars_ansible(self):
        c=config();c["parametros"]={"ansible_connection":"local"}
        with self.assertRaises(ValueError):
            M.validar_config(c)
    def test_lanzamiento_y_duplicado(self):
        with tempfile.TemporaryDirectory() as d:
            cliente=Simulado();registro=str(Path(d)/"registro.sqlite")
            self.assertEqual(M.lanzar(cliente,config(),True,registro)["job"],99)
            with self.assertRaises(ValueError):
                M.lanzar(cliente,config(),True,registro)
            self.assertEqual(sum(c[0]=="POST" for c in cliente.calls),1)
            body=[c[2] for c in cliente.calls if c[0]=="POST"][0]
            self.assertEqual(body["extra_vars"]["revision_esperada"],REV)
    def test_uuid_no_permite_repeticion_con_otro_cambio(self):
        with tempfile.TemporaryDirectory() as d:
            c=config()
            c["id_evento"]="00000000-0000-4000-8000-000000000001"
            cliente=Simulado()
            registro=str(Path(d)/"registro.sqlite")
            M.lanzar(cliente,c,True,registro)
            c["id_cambio"]="TEST-002"
            with self.assertRaises(ValueError):
                M.lanzar(cliente,c,True,registro)
            self.assertEqual(sum(x[0]=="POST" for x in cliente.calls),1)
    def test_successful_sin_hosts_no_es_evidencia(self):
        class Vacio:
            def llamar(self,*args):
                return {"count":0,"results":[]}
        with self.assertRaises(ValueError):
            M.verificar_host(Vacio(),99,"dev01.lab")
if __name__=="__main__":
    unittest.main()
