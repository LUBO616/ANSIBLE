# Configuración de P003 en Ansible Automation Platform

## Recursos

| Recurso | Configuración |
|---|---|
| Project | Repositorio ANSIBLE; revisión Git completa del cambio |
| Inventario DEV | Un host o grupo `p003_dev`, incluido en `p003_objetivos` |
| Inventario QA | Un host o grupo `p003_qa`, incluido en `p003_objetivos` |
| Machine Credential DEV / QA | Usuario SSH, clave y elevación de privilegios de cada ambiente |
| Execution Environment | Ansible Core compatible y Python; imagen fijada por digest en la plataforma |
| Almacén de artefactos | Bundle persistente fuera del espacio efímero del EE |

En cada host del inventario se definen `ansible_host`, `p003_ambiente_host` y `p003_vmid`. Las direcciones reales se configuran en AAP; el inventario publicado usa IPs de documentación.

El Project se sincroniza con una revisión fija de Git antes de la ejecución. Durante el cambio no debe actualizarse a otra revisión ni aceptar una rama distinta en el lanzamiento. La comprobación `awx_project_revision == revision_esperada` en los playbooks mutadores detiene un job que reciba código distinto al aprobado.

La API DNF4 se importa en el nodo gestionado, no en el EE. La imagen del EE debe tener capacidad de conexión SSH y ejecutar los módulos incluidos en `ansible-core`. No necesita incorporar los RPMs de parcheo.

## Plantillas

Crear variantes DEV y QA para los playbooks de precheck, aplicación, reinicio y postcheck. Usar nombres descriptivos y un inventario fijo por variante.

| Nombre base | Playbook desde la raíz | Privilegios | Concurrencia |
|---|---|---|---|
| P003 · Precheck | `proyectos/p003-parcheo-seguridad/playbooks/01-precheck.yml` | Become | Desactivada |
| P003 · Preparar lote | `proyectos/p003-parcheo-seguridad/playbooks/00-preparar-lote.yml` | Become; solo DEV | Desactivada |
| P003 · Distribuir lote | `proyectos/p003-parcheo-seguridad/playbooks/00-distribuir-lote.yml` | Become | Desactivada |
| P003 · Aplicar | `proyectos/p003-parcheo-seguridad/playbooks/02-parcheo-seguridad.yml` | Become | Desactivada |
| P003 · Reiniciar | `proyectos/p003-parcheo-seguridad/playbooks/03-reinicio-controlado.yml` | Become | Desactivada |
| P003 · Postcheck | `proyectos/p003-parcheo-seguridad/playbooks/04-postcheck.yml` | Become | Desactivada |

No activar ejecución simultánea ni paralelismo contra un mismo destino. El playbook de aplicación usa `serial: 1`, pero esa opción no coordina dos jobs independientes.

## Variables y controles

Mantener en las plantillas o en una configuración controlada:

- `ambiente` e inventario/límite correspondientes.
- `revision_esperada`, `p003_lote_id`, `p003_lote_sha256` y referencia del cambio.
- `p003_snapshot_previo` verificado en Proxmox para la VM de esa plantilla.
- `autorizar_cambios: true` solo en el camino aprobado de aplicación.
- `autorizar_reinicio: true` solo en la ventana autorizada de reinicio.
- En QA, `aprobacion_dev` con la referencia del registro de aprobación y evidencia del mismo lote.

Los campos de encuesta son entradas, no mecanismos de autorización. Los booleanos se definen como valores YAML/JSON reales en la configuración controlada; una cadena `"true"` se rechaza. La autorización efectiva se sostiene con permisos AAP, nodos de aprobación y restricción de lanzamiento directo de las plantillas mutadoras.

Las credenciales SSH, sudo y del almacén de artefactos se inyectan desde AAP. El `ssh-agent` de una terminal del host AAP no se hereda automáticamente por los Execution Environments. El host key checking y la confianza TLS se configuran en el EE conforme a la política del laboratorio; no se desactivan globalmente como solución a un error de conexión.

## Workflow de cambio

La preparación y la distribución producen el artefacto revisable antes del cambio. Después, configurar esta secuencia:

```mermaid
flowchart TD
    A[Precheck DEV] --> B{Aprobar ventana DEV}
    B -->|Aprobada| C[Aplicar DEV]
    C --> D[Reinicio autorizado DEV]
    D --> E[Postcheck DEV]
    E --> F{Aprobar promoción QA}
    F -->|Aprobada| G[Precheck QA]
    G --> H[Aplicar QA]
    H --> I[Reinicio autorizado QA]
    I --> J[Postcheck QA]
    B -->|Rechazo o vencimiento| K[Detener]
    F -->|Rechazo o vencimiento| K
```

Solo las conexiones **on success** deben conducir a aplicación o promoción. Los caminos **on fail** o **always** pueden conservar evidencia y registrar el incidente; no aplican parches ni aprueban el siguiente ambiente. El workflow debe detenerse si una aprobación vence.

La aprobación QA revisa jobs DEV, pruebas funcionales, hash del lote, revisión Git, snapshot y ventana QA. El texto `aprobacion_dev` enlaza ese registro; no reemplaza al aprobador ni demuestra por sí solo que una prueba ocurrió. La documentación oficial explica los [nodos de aprobación de AAP 2.7](https://docs.redhat.com/en/documentation/red_hat_ansible_automation_platform/2.7/develop-ref_controller_approval_nodes).

## Evidencia que se conserva

Guardar ID de workflow, jobs hijos, resultado de las aprobaciones, revisión SCM efectiva, hash del lote, recibos del host y pruebas de la aplicación. AAP mantiene los eventos de ejecución; los RPMs requieren almacenamiento de artefactos independiente. No introducir un job de aprobación automática para demostrar que el flujo funciona.

La aplicación y el postcheck publican `p003_evidencia` mediante `set_stats` solo después de verificar sus resultados. El artefacto incluye etapa (`aplicacion` o `postcheck`), ambiente, cambio, revisión, lote, SHA-256, host y huella RPM; el postcheck añade `kernel_validado`. Las plantillas AAP de este contrato procesan un único host por ambiente. P020 comprueba estos resultados y los resúmenes de hosts: un job `successful` sin hosts procesados no acredita la ejecución.

La [especificación de recursos](diseno-workflow.yml) sirve para revisar la configuración y sus dependencias. Es un contrato de despliegue legible, no un export nativo de la API de AAP ni una afirmación de que los recursos ya existen.

