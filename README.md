<div align="center">

![ANSIBLE LAB: automatización, control y evidencia](recursos/animaciones/portada.gif)

# ANSIBLE LAB

### Automatización aplicada. Cambios trazables. Recuperación preparada.

**Ángel Lubo · [LUBO616](https://github.com/LUBO616)**  
Portafolio de ingeniería · Edición 2026.12 · Documentación en español

[Explorar proyectos](#catalogo-de-proyectos) · [Proyecto P003](proyectos/p003-parcheo-seguridad/README.md) · [Documentación](docs/README.md) · [Vista sin animación](README-sin-animacion.md)

</div>

## Propósito

Construir automatizaciones que se puedan revisar, repetir y recuperar. Este repositorio reúne veinte proyectos de Linux, seguridad, plataformas e integración: desde descubrir sistemas hasta coordinar una promoción de parches entre DEV y QA.

El laboratorio utiliza Proxmox VE, Ansible Automation Platform, Vault y Concert. El código se organiza por proyecto, con entradas explícitas, procedimientos, límites operativos y criterios de aceptación. La presentación interactiva se encuentra en **[portafolio/index.html](portafolio/index.html)**; abrir el archivo localmente para recorrerla.

## Proyecto principal · P003

### Un lote. Dos ambientes. Una decisión registrada.

P003 prepara un lote de paquetes y un manifiesto verificable, compara la línea base, aplica el cambio con autorización y separa el reinicio de la comprobación posterior. La promoción a QA conserva la identidad del código y del lote evaluado en DEV.

La documentación incluye integración con AAP, requisitos de ejecución, verificaciones y recuperación mediante un punto previamente registrado. Las firmas RPM, hashes y controles de alcance complementan la aprobación operativa.

**[Abrir P003 →](proyectos/p003-parcheo-seguridad/README.md)**

## Catálogo de proyectos

| Código | Proyecto | Área | Entrega principal |
|---|---|---|---|
| [P001](proyectos/p001-descubrimiento-linux/README.md) | Descubrimiento de Linux | Fundamentos | Informe del estado inicial |
| [P002](proyectos/p002-configuracion-base/README.md) | Configuración base | Fundamentos | Configuración y comprobación posterior |
| [P003](proyectos/p003-parcheo-seguridad/README.md) | Parches de seguridad | Operación | Manifiesto, precheck y postcheck |
| [P004](proyectos/p004-deteccion-desviaciones/README.md) | Detección de desviaciones | Operación | Informe de diferencias |
| [P005](proyectos/p005-despliegue-web/README.md) | Despliegue web | Operación | Servicio validado y recuperación |
| [P006](proyectos/p006-recuperacion/README.md) | Recuperación controlada | Operación | Runbook y verificaciones de recuperación |
| [P007](proyectos/p007-hardening-linux/README.md) | Hardening de Linux | Seguridad | Configuración validada y respaldo |
| [P008](proyectos/p008-auditoria-cumplimiento/README.md) | Auditoría de cumplimiento | Seguridad | ARF, reporte y resumen |
| [P009](proyectos/p009-secretos-vault/README.md) | Secretos con Vault | Seguridad | Lectura validada sin exposición |
| [P010](proyectos/p010-certificados-tls/README.md) | Certificados TLS | Seguridad | Certificado y clave protegida |
| [P011](proyectos/p011-contenedores-podman/README.md) | Contenedores con Podman | Plataformas | Servicio rootless y validación |
| [P012](proyectos/p012-aprovisionamiento-proxmox/README.md) | Aprovisionamiento Proxmox | Plataformas | Tarea API y VM detenida |
| [P013](proyectos/p013-observabilidad/README.md) | Observabilidad | Plataformas | Reglas y dashboard versionado |
| [P014](proyectos/p014-respaldos/README.md) | Respaldos verificables | Operación | Copia con sumas y validación |
| [P015](proyectos/p015-automatizacion-redes/README.md) | Automatización de redes | Integración | Evidencia de conectividad |
| [P016](proyectos/p016-event-driven-ansible/README.md) | Event-Driven Ansible | Integración | Decisión y acción controlada |
| [P017](proyectos/p017-cicd-aap/README.md) | CI/CD con AAP | Integración | ID de job y resultado |
| [P018](proyectos/p018-remediacion-seguridad/README.md) | Remediación de seguridad | Seguridad | Cambio y comprobación dirigida |
| [P019](proyectos/p019-concert-aap/README.md) | Concert + AAP | Integración | Job correlacionado y estado |
| [P020](proyectos/p020-orquestacion-integral/README.md) | Orquestación integral | Integración | Promoción trazable de DEV a QA |

## Arquitectura

```mermaid
flowchart TD
    G[Git: revisión aprobada] --> A[AAP: ejecución]
    V[Vault: identidad y secretos] --> A
    C[Concert: coordinación] -. API .-> A
    A --> D[DEV]
    D --> E[Validación y aprobación]
    E --> Q[QA]
    P[Proxmox: recuperación] --> D
    P --> Q
    Q -. métricas .-> M[Observabilidad]
```

Consultar [topología y responsabilidades](docs/arquitectura/laboratorio.md). Las integraciones indicadas en el diseño se validan por proyecto.

## Inicio

```bash
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements-ci.txt
python herramientas/validar_repositorio.py
python herramientas/ejecutar_pruebas.py
python herramientas/comprobar_sintaxis.py
ansible-lint
```

Estos controles trabajan sobre el repositorio y datos de prueba locales. Para ejecutar automatizaciones, seguir el README del proyecto, preparar un inventario privado y configurar las credenciales correspondientes. **[Guía de inicio](docs/guias/inicio.md)** · **[Integración con AAP](docs/guias/aap.md)**

## Estado y alcance

Las implementaciones se acompañan de comprobaciones locales de estructura, sintaxis y comportamiento. La [bitácora de infraestructura](docs/operacion/bitacora.md) registra la instalación de las plataformas, conectividad y snapshots ya preparados. La ejecución de extremo a extremo de los proyectos nuevos, incluida la aplicación de parches P003, requiere su registro de laboratorio.

El [informe de validación](docs/calidad/validacion.md) identifica qué se comprobó, con qué herramientas y cuáles son los límites. Los ejemplos públicos usan direcciones de documentación y no incluyen secretos ni resultados operativos sin revisar.

## Organización

| Ruta | Contenido |
|---|---|
| `proyectos/` | Veinte implementaciones y sus procedimientos |
| `docs/` | Arquitectura, AAP, operación y calidad |
| `metodologia/` | Reglas de cambio, evidencia y aceptación |
| `inventarios/` | Ejemplos públicos; los inventarios privados se excluyen |
| `herramientas/` | Validadores y construcción del portal |
| `pruebas/` | Regresiones de los controles comunes |
| `portafolio/` | Presentación interactiva y documentación navegable |
| `recursos/` | Identidad visual y animación |
| `.github/` | CI, publicación manual y plantillas de colaboración |

## Criterios de ingeniería

- Destinos y permisos definidos por proyecto y ambiente.
- Verificación TLS, huellas SSH y secretos fuera de Git.
- Observación previa, autorización de cambios y comprobación posterior.
- Artefactos identificables y recuperación con alcance explícito.
- Evidencia que diferencia pruebas locales de ejecuciones reales.

**[Método de trabajo](metodologia/README.md)** · **[Contribuciones](CONTRIBUTING.md)** · **[Seguridad](SECURITY.md)** · **[Historial](CHANGELOG.md)**

## Presentación y publicación

La identidad visual utiliza negro, rojo y tipografía técnica. El portal permite buscar proyectos, filtrar dominios y consultar documentación; dispone de control de movimiento y respeta la preferencia de animación reducida. El README mantiene una variante estática.

[Integrar el contenido en GitHub](docs/guias/github.md) preserva el historial y permite revisar la renovación mediante Pull Request. GitHub Pages se publica con un workflow manual, separado del control de calidad.

## Licencia y referencias

Código original bajo [licencia MIT](LICENSE). Las marcas de los productos pertenecen a sus titulares. Proyecto independiente de laboratorio y aprendizaje aplicado.

Fuentes: [documentación técnica oficial](docs/referencias.md).
