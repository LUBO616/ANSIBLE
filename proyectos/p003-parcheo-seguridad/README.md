# P003 · Gestión controlada de parches de seguridad

**Un mismo lote de paquetes. Dos ambientes. Una aprobación trazable.**

P003 organiza el parcheo de Rocky Linux y RHEL 10 en una secuencia verificable: evaluar, preparar un lote inmutable, probarlo en DEV, aprobar su promoción y aplicar exactamente ese contenido en QA. La revisión de Git identifica la automatización; el SHA-256 del lote identifica los paquetes. Ambos se registran por separado.

| Aspecto | Alcance |
|---|---|
| Sistemas objetivo | Rocky Linux / RHEL 10, x86_64, Python 3.11+ y API DNF4 |
| Ejecución | Ansible CLI o Automation Controller de AAP |
| Selección | Actualizaciones asociadas a avisos de seguridad y dependencias resueltas |
| Promoción | Archivo `tar.gz` con manifiesto, NEVRAs y SHA-256 de cada RPM |
| Recuperación | Snapshot frío de la VM, verificado antes de la ventana |
| Código | Implementado con módulos `ansible.builtin` y herramienta Python |
| Validación | Pruebas offline y sintaxis; transacción real DEV→QA pendiente |

## Problema que resuelve

Ejecutar `dnf update --security` en DEV y repetirlo días después en QA puede seleccionar paquetes distintos si cambian los repositorios. Una revisión fija del playbook tampoco congela el contenido de esos repositorios.

Este proyecto prepara el conjunto de RPMs una sola vez. El manifiesto conserva la línea base instalada y las versiones exactas que se incorporarán o retirarán. Antes de aplicar, se verifican el archivo completo, cada RPM, sus firmas GPG y la resolución local de la transacción. Si DEV y QA no parten de la misma línea base, el proceso se detiene.

## Flujo de trabajo

```mermaid
flowchart TD
    A[Precheck y línea base] --> B[Preparar lote inmutable]
    B --> C[Revisar lote y snapshot]
    C --> D[Aplicar en DEV]
    D --> E[Reiniciar y validar DEV]
    E --> F{Aprobación de promoción}
    F -->|Aprobada| G[Verificar lote y baseline QA]
    G --> H[Aplicar y validar QA]
    F -->|Rechazada| I[Detener promoción]
    D -->|Fallo| J[Evaluar recuperación]
    H -->|Fallo| J
```

## Contenido operativo

| Archivo | Función |
|---|---|
| [01-precheck.yml](playbooks/01-precheck.yml) | Salud, espacio, servicios, SELinux, RPMDB y disponibilidad de DNF4 |
| [00-preparar-lote.yml](playbooks/00-preparar-lote.yml) | Resolver y descargar en un único DEV, sin instalar RPMs |
| [00-distribuir-lote.yml](playbooks/00-distribuir-lote.yml) | Distribuir desde HTTPS con checksum y validación de línea base |
| [02-parcheo-seguridad.yml](playbooks/02-parcheo-seguridad.yml) | Aplicar el lote autorizado, un host a la vez |
| [03-reinicio-controlado.yml](playbooks/03-reinicio-controlado.yml) | Reiniciar con autorización separada y comprobar el kernel |
| [04-postcheck.yml](playbooks/04-postcheck.yml) | Comparar la RPMDB final con el resultado aprobado |
| [lote.py](herramientas/lote.py) | Crear y verificar manifiestos, firmas y transacciones DNF |
| [Pruebas](tests/README.md) | Casos offline de integridad y rechazo seguro |

## Inicio de evaluación

Desde la raíz del repositorio, adaptar una copia privada del inventario a las direcciones reales. El ejemplo utiliza direcciones de documentación y no apunta a un laboratorio operativo.

```bash
cp proyectos/p003-parcheo-seguridad/inventarios/ejemplo.yml inventario.local.yml
ansible-playbook -i inventario.local.yml proyectos/p003-parcheo-seguridad/playbooks/01-precheck.yml --limit p003_dev -e '{"ambiente":"dev"}' --ask-become-pass
```

El precheck no instala paquetes ni modifica configuración del sistema. La preparación posterior escribe caché de DNF y artefactos; la distribución instala la herramienta de verificación en `/var/lib/p003/bin`. Los cambios de paquetes requieren `autorizar_cambios: true` como booleano YAML/JSON y un cambio identificado.

## Documentación

- [Diseño y límites](docs/diseno.md): formato del lote, controles, reproducibilidad y restricciones.
- [Runbook de ejecución](docs/operacion.md): preparación, distribución, DEV, QA y reinicio.
- [Configuración de AAP](aap/README.md): inventarios, credenciales, plantillas y aprobaciones.
- [Recuperación](docs/recuperacion.md): reversión de una VM y conservación de evidencia.
- [Criterios de validación](docs/validacion.md): aceptación funcional y evidencia pendiente.
- [Registro del laboratorio](evidencias/estado-laboratorio.md): estado observado y límites de la evidencia.
- [Referencias técnicas](docs/referencias.md): documentación primaria.

## Criterio de éxito

DEV y QA deben terminar con la misma huella de paquetes esperada, el lote y la revisión aprobados, servicios críticos activos, SELinux en `Enforcing` y un resultado de validación registrado. Un `PLAY RECAP` exitoso, por sí solo, no demuestra que una aplicación siga funcionando ni que todos los avisos de seguridad hayan desaparecido de los repositorios.

