# Desarrollo y contribuciones

## Flujo

1. Crear una rama por cambio: `feat/p003-validacion` o `fix/p009-timeout`.
2. Definir objetivo, destino, efecto y recuperación antes de modificar automatizaciones.
3. Actualizar código y documentación del mismo proyecto.
4. Ejecutar los controles locales descritos en [calidad](docs/calidad/validacion.md).
5. Presentar un Pull Request con resultado de las pruebas y límites conocidos.
6. Integrar después de revisión; promover a AAP una revisión de Git identificable.

## Convenciones

Documentación, nombres de tareas y mensajes operativos en español. Los identificadores exigidos por Ansible, APIs y herramientas conservan su sintaxis original. Utilizar módulos FQCN, variables YAML tipadas, tareas de lectura con `changed_when: false` y condiciones de fallo explícitas.

Cada proyecto contiene alcance, requisitos, entradas, procedimiento, validación y recuperación. Los archivos de ejemplo deben identificarse como tales. Los registros reales se conservan fuera de Git y se publica solo un resumen revisado sin datos sensibles.

## Criterios de aceptación

- YAML y JSON válidos, sin claves duplicadas.
- Playbooks que pasan `--syntax-check` con el entorno registrado.
- Pruebas de comportamiento para los validadores y clientes que se modifiquen.
- Referencias locales resolubles y catálogo coherente.
- Ninguna credencial ni declaración de éxito sin evidencia.
- Cambio y reversión delimitados; evitar variables que amplíen el alcance silenciosamente.

La licencia MIT cubre el código original del repositorio. Cualquier dependencia o material externo conserva su licencia y atribución correspondientes.
