# P008 · Auditoría de cumplimiento con OpenSCAP

**Estado:** evaluación implementada y pruebas unitarias del resumen incluidas. El escaneo real queda pendiente de laboratorio.

## Objetivo

Ejecutar una evaluación XCCDF reproducible, conservando el datastream utilizado, su SHA256, el perfil seleccionado, la versión de OpenSCAP y los informes. El flujo no utiliza `--remediate` ni descarga contenido remoto durante la evaluación.

Una evaluación técnica puede encontrar controles fallidos, no aplicables, no seleccionados, con errores o desconocidos. Estos estados no equivalen a CVE y un porcentaje de reglas aprobadas no representa una certificación de cumplimiento.

## Preparación

El escáner `oscap` y el contenido aprobado deben existir previamente en el destino. Su instalación forma parte de un cambio distinto para no alterar el sistema evaluado desde este trabajo. Se requiere SSH, Python 3 y sudo para comprobar reglas que necesitan privilegios.

Identificar el contenido correspondiente a la distribución exacta y los perfiles disponibles:

```bash
oscap --version
oscap info /ruta/al/datastream-aprobado.xml
sha256sum /ruta/al/datastream-aprobado.xml
```

No sustituir un datastream de RHEL por uno de Rocky sin revisar su aplicabilidad. El nombre y el perfil del ejemplo son orientativos; la combinación válida depende del paquete de contenido instalado. El SHA256 de ceros incluido debe reemplazarse por el del contenido aprobado, por lo que el ejemplo no puede ejecutar un escaneo accidentalmente.

## Variables

| Variable | Función |
| --- | --- |
| `autorizar_evaluacion` | Booleano de aprobación del escaneo, inicialmente `false`. |
| `p008_evaluacion_id` | Identificador nuevo por ejecución; protege evidencias anteriores. |
| `p008_datastream` | Ruta absoluta al XML regular del destino. |
| `p008_sha256_datastream` | SHA256 aprobado del archivo exacto. |
| `p008_perfil` | Identificador XCCDF presente en el datastream. |
| `p008_salida_local` | Directorio privado de evidencias en el ejecutor. |

## Ejecución

```bash
ansible-playbook -i /ruta/privada/inventario.yml playbooks/evaluar.yml --limit nodo_dev -e @/ruta/privada/p008.yml -e '{"autorizar_evaluacion": true}'
```

Los informes se crean bajo `/var/tmp/ansible-p008-<evaluacion_id>/` en el destino y se recuperan al ejecutor. El retorno `0` o `2` de `oscap xccdf eval` se admite como resultado de evaluación; otros códigos hacen fallar el trabajo. Un `2` no se presenta como cumplimiento satisfactorio. Las salidas completas deben inspeccionarse para distinguir reglas fallidas de errores de evaluación.

El proyecto no admite `--check` porque el informe requiere ejecutar efectivamente el escáner. `changed` corresponde a evidencias generadas, no a remediación de configuración.

## Resumen y pruebas locales

```bash
python3 herramientas/resumir_xccdf.py /ruta/privada/resultados.xml
python3 -m unittest discover -s pruebas -v
```

El resumen cuenta cada resultado de regla o instancia, conserva su categoría y rechaza archivos sin resultados, resultados desconocidos, instancias duplicadas o varias evaluaciones sin selección. Para un XML con varios `TestResult`, utilizar `--result-id`. Las pruebas incluidas utilizan XML sintético y verifican también la distinción entre `fail`, `error` y exclusiones. No son evidencia de un escaneo del laboratorio.

## AAP, aceptación y reversión

Usar una plantilla de evaluación con sudo, revisión SCM fija e inventario DEV. La aprobación controla el alcance y el momento del escaneo. Los XML y HTML pueden incluir información interna; exportarlos a almacenamiento privado antes de finalizar el Execution Environment. El artefacto del trabajo contiene solo el identificador y el código de evaluación.

Aceptar la ejecución cuando el contenido y perfil están identificados, los informes existen, el resumen coincide con el XML y se han revisado reglas desconocidas o con error. La remediación debe planificarse por separado, mediante P018 o un proyecto que controle específicamente la configuración afectada. La reversión se limita a la retención de informes, porque este proyecto no aplica los cambios sugeridos por el escáner.

## Referencias

- [OpenSCAP: manual de uso](https://static.open-scap.org/openscap-1.3/oscap_user_manual.html).
- [ComplianceAsCode: contenido de seguridad](https://github.com/ComplianceAsCode/content).
