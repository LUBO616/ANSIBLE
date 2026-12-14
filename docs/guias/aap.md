# Integración con Ansible Automation Platform

## Repositorio y proyecto SCM

Crear un proyecto SCM de tipo Git con la URL del repositorio. Para una promoción controlada, utilizar una etiqueta o revisión aprobada y registrar `scm_revision` de la ejecución. Evitar cambiar `main` durante una promoción activa. Un proyecto sincronizado acredita acceso al código, no conectividad a los hosts.

La instalación de referencia es AAP 2.7 containerizado. La nomenclatura de menús y campos puede variar por actualización; la [documentación oficial de la versión](https://docs.redhat.com/en/documentation/red_hat_ansible_automation_platform/2.7) define su uso.

## Inventarios y credenciales

Crear inventarios independientes de DEV y QA. Configurar la variable `ambiente` y los destinos reales. Las plantillas de trabajo deben vincularse a un inventario, un playbook y una credencial Machine con usuario SSH, clave privada y datos de elevación requeridos.

El Execution Environment ejecuta Ansible dentro de un contenedor. No hereda automáticamente `ssh-agent`, los archivos personales ni la CA del host físico. Verificar cómo se incorporan `known_hosts`, confianza TLS y archivos del lote en el EE o en el mecanismo de montaje soportado. No deshabilitar comprobaciones globales para resolver un fallo de conectividad.

Para variables secretas de API, crear una credencial personalizada que inyecte los nombres de entorno documentados por cada proyecto. Restringir quién puede ver/modificar las plantillas y qué variables pueden solicitarse al lanzar el job.

## Plantillas de trabajo

Cada proyecto documenta sus comandos e inputs. Al registrar una plantilla:

1. Elegir el playbook dentro de `proyectos/pNNN-*/playbooks/`.
2. Asignar un inventario concreto y un límite de hosts.
3. Seleccionar una imagen de Execution Environment probada y registrada por digest.
4. Establecer variables no secretas desde YAML. Mantener las autorizaciones desactivadas en plantillas de observación.
5. Asignar credenciales de privilegio mínimo y roles de ejecución separados de la edición.
6. Realizar una ejecución en DEV y registrar el ID antes de crear una ruta de promoción.

## P003: promoción

El workflow separa precheck, preparación, aplicación, reinicio cuando esté aprobado y postcheck. La promoción a QA requiere éxito y evidencia en DEV. Un nodo Approval de AAP debe tener tiempo de espera definido y una ruta de rechazo que finalice la operación. Un booleano en el inventario no autentica al aprobador.

El lote aprobado y su hash deben quedar disponibles en el contexto de ejecución por un canal privado. Los hosts QA reciben el mismo lote; no consultan actualizaciones nuevas para reemplazarlo. La recuperación utiliza el snapshot previamente registrado y una validación funcional independiente.

Seguir el [proyecto P003](../../proyectos/p003-parcheo-seguridad/README.md) para el contrato exacto de variables. P017, P019 y P020 documentan los clientes y la coordinación con la API. Sus IDs de objetos son ejemplos que deben resolverse en la instalación real.

## Verificación del resultado

Un job `successful` indica que las tareas cumplieron sus condiciones. La aceptación de la aplicación exige comprobar servicios y pruebas funcionales propias. Registrar también fallos y estados parciales. Las credenciales, stdout sin revisar y exportaciones completas de AAP permanecen fuera del repositorio público.
