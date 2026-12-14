# P019 · IBM Concert y AAP

Contrato de integración para que Concert solicite ejecuciones controladas de P003 mediante la API pública de AAP. Incluye esquema JSON, adaptador validado y guía de composición del workflow.

**Estado:** contrato y adaptador implementados; composición, exportación y ejecución del workflow en la versión instalada de Concert pendientes.

## Responsabilidades

Concert conserva la solicitud, correlación y resultado del flujo. AAP autentica, autoriza y ejecuta la automatización. Vault puede suministrar el token del conector mediante una identidad de privilegio mínimo; no se usa el token root.

Los IDs permitidos se configuran en un mapa administrado. La entrada no puede elegir una plantilla arbitraria, enviar variables ansible_* ni ampliar el inventario. Los ejemplos contienen IDs de muestra y hashes vacíos: se completan con valores reales después de revisar el commit y lote.

## Preparación y prueba

Leer [la especificación del workflow](docs/workflow-concert.md). Preparar copias privadas del mapa y de la solicitud.

```bash
python3 herramientas/preparar_solicitud.py --entrada /ruta/privada/evento.json --mapa /ruta/privada/mapa.json --salida /ruta/privada/solicitud-aap.json
python3 ../p017-cicd-aap/herramientas/aap_api.py --config /ruta/privada/solicitud-aap.json
python3 -m unittest discover -s tests -v
```

El adaptador solo crea una solicitud local; no inicia trabajos. El segundo comando realiza el precheck de AAP. La ejecución autorizada utiliza P017 o los nodos HTTP equivalentes de Concert.

## Seguridad de la integración

La conexión sale desde el runtime de Concert, no desde el navegador del operador. Debe existir conectividad HTTPS al gateway y confianza en su CA. La credencial se limita a las plantillas requeridas. Para QA, comprobar una aprobación independiente y el resultado DEV del mismo lote; P020 aporta un ejemplo verificable.

El archivo de esquema documenta campos y tipos. La validación efectiva se realiza también en Python y en los playbooks, evitando confiar únicamente en la UI.

## Recuperación

Un fallo antes del POST no inicia un cambio. Después del POST, usar el job ID para determinar su estado; no asumir que un timeout significa cancelación. La reversión de hosts corresponde a P003 y la del flujo consiste en desactivar su activación y restaurar la versión exportada del workflow.

## Referencias

- [AAP 2.7: API del gateway](https://docs.redhat.com/en/documentation/red_hat_ansible_automation_platform/2.7/upgrade-con_upgrade_api_changes_27).
- [AAP 2.7: lanzamiento de plantillas](https://docs.redhat.com/en/documentation/red_hat_ansible_automation_platform/2.7/develop-proc_controller_launch_job_template).
- [IBM Concert: documentación del producto](https://www.ibm.com/docs/en/concert).
