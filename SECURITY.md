# Seguridad del repositorio

## Alcance

Contenido para laboratorios autorizados. Los ejemplos de infraestructura, endpoints y eventos son referencias adaptables. Las credenciales se inyectan en tiempo de ejecución desde AAP, variables de entorno controladas o un gestor de secretos.

## Reportar un problema

Para una vulnerabilidad, usar **Security → Report a vulnerability** cuando el repositorio tenga habilitado el reporte privado. Si no está disponible, abrir un issue que solicite un canal de contacto sin publicar credenciales, pruebas de explotación ni datos de sistemas. La habilitación del reporte privado es una configuración del repositorio, independiente de estos archivos.

Un reporte útil incluye proyecto, revisión de Git, versiones relevantes, efecto esperado, efecto observado y reproducción con datos sintéticos. No adjuntar tokens, claves SSH, claves de desellado, snapshots ni logs sin revisar.

## Controles de ejecución

- Separación de DEV y QA, límites de hosts y permisos mínimos en AAP.
- Aprobación explícita para cambios y reinicios; los valores YAML deben ser booleanos.
- Verificación TLS y huellas SSH. La confianza en la CA se configura en el entorno ejecutor.
- Datos sensibles con `no_log`, sin registros en Git ni parámetros secretos en la línea de comandos.
- Artefactos de parcheo identificados por hash y aprobados fuera de la máquina objetivo.
- CI sin credenciales del laboratorio, sin conexiones a hosts y sin despliegues por `push`.

## Dependencias

`requirements-ci.txt` fija el entorno de comprobación de esta entrega. No representa una promesa de soporte indefinido. Evaluar cambios de versión con una rama y repetir los controles. La compatibilidad del producto AAP se determina mediante la matriz vigente del fabricante y el Execution Environment seleccionado.

Las revisiones automáticas reducen errores, pero no sustituyen una revisión de alcance, restauración probada y validación de la aplicación.
