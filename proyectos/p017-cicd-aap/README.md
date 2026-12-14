# P017 · CI/CD y AAP

Contrato entre código revisado, proyecto AAP fijado a un commit y lanzamiento controlado por API. La inspección es la operación predeterminada; aplicar cambios requiere autorización explícita y un registro persistente de solicitudes.

**Estado:** cliente implementado y pruebas de contrato con transporte simulado. Lanzamiento real y validación integral pendientes.

## Separación de responsabilidades

La integración continua del repositorio valida código; no dispone de credenciales del laboratorio ni aplica parches al recibir un push. El despliegue se inicia deliberadamente desde un operador o un sistema de orquestación autorizado.

El cliente de este proyecto admite la demostración versionada y los cuatro playbooks de P003. La lista está en PLAYBOOKS; ampliar su alcance requiere revisión de código. Los inventarios contienen exactamente un host: dev01.lab o qa01.lab, según el ambiente. En P003 ese host debe pertenecer al grupo p003_objetivos; adaptar los nombres de los inventarios de ejemplo a estos nombres del contrato. No se admiten all, comodines ni patrones Ansible en limit.

## Preparación de AAP

1. Crear un Project asociado a este repositorio. Fijar SCM Branch al SHA completo del commit revisado y sincronizarlo. Desactivar Update revision on launch.
2. Crear una plantilla con el playbook autorizado, inventario y credencial del ambiente. Habilitar Prompt on launch para Limit y Variables. Desactivar ejecuciones simultáneas y slicing.
3. Asignar a un token de servicio únicamente lectura de los objetos y ejecución de las plantillas autorizadas.
4. Confiar en la CA del gateway desde el cliente. Usar AAP_URL=https://host:puerto, AAP_TOKEN y, cuando sea necesario, AAP_CA_BUNDLE con ruta PEM.
5. Completar solicitud.example.json en un archivo privado. Los IDs son ejemplos; revision debe contener el SHA real.

## Inspección y lanzamiento

```bash
python3 herramientas/aap_api.py --config /ruta/privada/solicitud.json --validar-config
python3 herramientas/aap_api.py --config /ruta/privada/solicitud.json
python3 herramientas/aap_api.py --config /ruta/privada/solicitud.json --lanzar --autorizar-cambios --registro /ruta/privada/ejecuciones.sqlite --esperar 1800
```

El primer comando no usa la red. El segundo consulta AAP sin lanzar. El tercero requiere un directorio privado 0700 para la base de registro; el archivo se crea 0600. Los secretos se suministran mediante el entorno o una credencial, nunca como argumentos ni en JSON.

## Garantías y límites

Antes del POST se comprueban proyecto, inventario, playbook, commit sincronizado, host único y entradas requeridas. AAP no debe ignorar ningún campo enviado. El código del trabajo comprueba además awx_project_revision contra revision_esperada **antes de modificar hosts**, cubriendo cambios de configuración entre la inspección y el arranque.

La base impide relanzar la misma solicitud desde el mismo cliente. Si la solicitud incluye id_evento, su UUID se usa como clave de deduplicación aunque cambien otros campos; una promoción posterior utiliza un evento nuevo. No ofrece exclusión global entre varios clientes: compartir un servicio de coordinación o utilizar RBAC y una única instancia de orquestación. Ante un timeout de POST, consultar AAP antes de crear otro intento; el servidor pudo recibir la solicitud.

Al esperar un trabajo exitoso, se exige un resumen del único host esperado con tareas ejecutadas y sin errores, inalcanzables, rescates ni errores ignorados. Un estado successful sin hosts no se acepta. El cliente valida la identidad de código, no certifica que una aplicación haya quedado funcional. P003 aporta validaciones del lote, sistema y postcheck.

## Reversión y validación

Un fallo no dispara otro cambio ni un rollback automático. Consultar el ID de trabajo, conservar la evidencia y utilizar el runbook del proyecto ejecutado. Una ejecución detenida o fallida puede haber aplicado cambios parciales.

```bash
python3 -m unittest discover -s tests -v
```

Los tests comprueban rechazo de HTTP, ausencia de autorización, revisión errónea, patrones de hosts, variables fuera del contrato y solicitudes repetidas. El transporte simulado no acredita conectividad con el gateway real.

## Referencias

- [AAP 2.7: cambios de API y prefijo del gateway](https://docs.redhat.com/en/documentation/red_hat_ansible_automation_platform/2.7/upgrade-con_upgrade_api_changes_27).
- [AAP 2.7: lanzamiento e identidad del trabajo](https://docs.redhat.com/en/documentation/red_hat_ansible_automation_platform/2.7/develop-proc_controller_launch_job_template).
- [Python ssl: contexto de cliente verificable](https://docs.python.org/3/library/ssl.html).
