# P001 · Descubrimiento de infraestructura Linux

**Estado:** implementación de referencia. La ejecución integral sobre los destinos queda pendiente de validación.

## Problema y objetivo

Una automatización necesita identificar el sistema que administra. Este proyecto produce un registro JSON por activo con distribución, versión, kernel, Python, memoria, procesadores, sistemas de archivos y servicios. La lista de paquetes es opcional para reducir tamaño y tiempo de consulta. No instala paquetes ni modifica la configuración del destino.

El recorrido es **inventario → SSH → hechos seleccionados → JSON privado en el ejecutor**. La información de montajes, servicios y direcciones puede revelar detalles de infraestructura; las salidas están excluidas de Git.

## Requisitos

- Ansible Core 2.16 o superior en el ejecutor; Python 3 en los destinos.
- Cuenta SSH con permiso de lectura de la información del sistema.
- Inventario del grupo `laboratorio` y huellas SSH verificadas.
- Espacio de escritura en el ejecutor. En AAP, un directorio del Execution Environment es temporal; debe exportarse a almacenamiento de evidencias si se necesita conservarlo.

## Entradas

| Variable | Tipo | Uso |
| --- | --- | --- |
| `p001_incluir_paquetes` | booleano | Incluye el inventario RPM/DEB; valor inicial `false`. |
| `p001_directorio_salida` | ruta | Directorio privado del ejecutor para los JSON. |
| `ambiente` | texto | Clasificación del activo, por ejemplo `dev` o `qa`. |

El inventario incluido utiliza direcciones reservadas para documentación. Se debe copiar a un inventario privado y sustituir los destinos. Los nombres de inventario se limitan a letras, números, punto, guion y guion bajo.

## Ejecución

Desde esta carpeta:

```bash
ansible-playbook -i /ruta/privada/inventario.yml playbooks/descubrir.yml --limit nodo_dev
ansible-playbook -i /ruta/privada/inventario.yml playbooks/descubrir.yml --limit nodo_dev -e '{"p001_incluir_paquetes": true}'
```

La primera ejecución debe limitarse a un activo. Después de revisar su JSON, puede ampliarse el alcance. Los comandos de consulta no cambian el destino; `changed` puede aumentar por la creación de evidencias en el ejecutor.

## AAP

Crear una plantilla de trabajo con este playbook, inventario DEV y credencial de máquina. No necesita escalamiento de privilegios en condiciones normales. Fijar la revisión SCM utilizada. La segunda plantilla, con inventario QA, puede reutilizar el mismo playbook. El contador `p001_activos_descubiertos` queda disponible como artefacto del trabajo; el JSON completo no se publica como artefacto para evitar exponer la topología.

## Validación y aceptación

1. El trabajo termina sin destinos inaccesibles.
2. Se genera exactamente un JSON por activo solicitado.
3. La distribución y el kernel coinciden con `cat /etc/os-release` y `uname -r` del destino.
4. La segunda ejecución conserva el contenido si no cambió el sistema.
5. El informe no contiene claves privadas, variables de entorno ni contenido de archivos de configuración.

`--check` permite revisar tareas compatibles, pero no crea las evidencias. La validación de AAP debe incluir la exportación efectiva de los informes antes de que termine el contenedor de ejecución.

## Reversión y límites

La reversión consiste en aplicar la política de retención a los informes del ejecutor. No se requieren cambios de retorno en los nodos. No sustituye una CMDB, un escáner de vulnerabilidades ni un inventario de aplicaciones dentro de contenedores.

## Referencias

- [Ansible: setup](https://docs.ansible.com/ansible/latest/collections/ansible/builtin/setup_module.html).
- [Ansible: service_facts](https://docs.ansible.com/ansible/latest/collections/ansible/builtin/service_facts_module.html).
- [Ansible: package_facts](https://docs.ansible.com/ansible/latest/collections/ansible/builtin/package_facts_module.html).
