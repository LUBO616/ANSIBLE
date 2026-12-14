# Catálogo de proyectos

Veinte implementaciones con alcance y requisitos independientes. P003 concentra el flujo de parcheo DEV → QA. El código implementado y las pruebas locales no equivalen a una validación contra el laboratorio.

| Código | Proyecto | Área | Entrega principal |
|---|---|---|---|
| [P001](p001-descubrimiento-linux/README.md) | Descubrimiento de Linux | Fundamentos | Informe del estado inicial |
| [P002](p002-configuracion-base/README.md) | Configuración base | Fundamentos | Configuración y comprobación posterior |
| [P003](p003-parcheo-seguridad/README.md) | Parches de seguridad | Operación | Manifiesto, precheck y postcheck |
| [P004](p004-deteccion-desviaciones/README.md) | Detección de desviaciones | Operación | Informe de diferencias |
| [P005](p005-despliegue-web/README.md) | Despliegue web | Operación | Servicio validado y recuperación |
| [P006](p006-recuperacion/README.md) | Recuperación controlada | Operación | Runbook y verificaciones de recuperación |
| [P007](p007-hardening-linux/README.md) | Hardening de Linux | Seguridad | Configuración validada y respaldo |
| [P008](p008-auditoria-cumplimiento/README.md) | Auditoría de cumplimiento | Seguridad | ARF, reporte y resumen |
| [P009](p009-secretos-vault/README.md) | Secretos con Vault | Seguridad | Lectura validada sin exposición |
| [P010](p010-certificados-tls/README.md) | Certificados TLS | Seguridad | Certificado y clave protegida |
| [P011](p011-contenedores-podman/README.md) | Contenedores con Podman | Plataformas | Servicio rootless y validación |
| [P012](p012-aprovisionamiento-proxmox/README.md) | Aprovisionamiento Proxmox | Plataformas | Tarea API y VM detenida |
| [P013](p013-observabilidad/README.md) | Observabilidad | Plataformas | Reglas y dashboard versionado |
| [P014](p014-respaldos/README.md) | Respaldos verificables | Operación | Copia con sumas y validación |
| [P015](p015-automatizacion-redes/README.md) | Automatización de redes | Integración | Evidencia de conectividad |
| [P016](p016-event-driven-ansible/README.md) | Event-Driven Ansible | Integración | Decisión y acción controlada |
| [P017](p017-cicd-aap/README.md) | CI/CD con AAP | Integración | ID de job y resultado |
| [P018](p018-remediacion-seguridad/README.md) | Remediación de seguridad | Seguridad | Cambio y comprobación dirigida |
| [P019](p019-concert-aap/README.md) | Concert + AAP | Integración | Job correlacionado y estado |
| [P020](p020-orquestacion-integral/README.md) | Orquestación integral | Integración | Promoción trazable de DEV a QA |

## Recorridos sugeridos

- **Operación Linux:** P001 → P002 → P004 → P005 → P006.
- **Parcheo con control:** P001 → P014 → P003 → P017.
- **Seguridad:** P007 → P008 → P018; P009 → P010 para identidad.
- **Plataformas:** P011 → P012 → P013.
- **Integración:** P015 → P016 → P017 → P019 → P020.

Cada README explica qué sistemas consulta o modifica. No ejecutar todos los proyectos como una única tarea sobre un inventario compartido.
