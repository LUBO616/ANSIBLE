# Plan de validación y aceptación

## Niveles de evidencia

| Nivel | Comprueba | No demuestra |
|---|---|---|
| YAML y sintaxis Ansible | Estructura de playbooks y resolución de tareas | Acceso real, firmas RPM o éxito de la transacción |
| Pruebas unitarias offline | Rechazo de datos alterados y guardas del motor | Compatibilidad completa de DNF4 con una VM concreta |
| Laboratorio DEV | Transacción real, arranque y pruebas funcionales | Aprobación para QA o estabilidad prolongada |
| Promoción QA | Mismo lote y código en el segundo ambiente | Cumplimiento universal o aptitud automática para producción |

Los fixtures de pruebas contienen bytes sintéticos y se crean en directorios temporales. Nunca se presentan como paquetes firmados ni evidencia del laboratorio.

## Casos que debe completar la ejecución DEV

| Caso | Resultado requerido | Evidencia |
|---|---|---|
| Precheck de DEV y QA | Salud aceptable; líneas base equivalentes | Jobs y huellas |
| Preparación de lote | RPMDB sin cambios y bundle verificable | Manifiesto, hash, salida |
| Hash incorrecto | Error antes de abrir transacción | Job negativo |
| RPM alterado | Rechazo de integridad | Prueba offline o copia de laboratorio |
| Dependencia faltante | Rechazo; no descarga alternativa en aplicación | Job negativo |
| Firma no confiada | Error; no importar claves automáticamente | Job negativo controlado |
| Línea base diferente | Rechazo antes de instalar | Job negativo en clon aislado |
| Aplicación DEV | Conjunto final exacto | Recibo, manifiesto y RPMDB |
| Segunda aplicación | Sin cambio de paquetes | Recibo `cambiado=false` |
| Reinicio | SSH recuperado y kernel esperado | Job y `kernel_activo` |
| Salud final | SELinux, servicios y prueba funcional correctos | Postcheck y prueba de aplicación |
| Recuperación | Retorno a línea base en un clon de prueba | Registro de snapshot y huella |

Las pruebas negativas con RPMs o firmas reales se hacen sobre copias del artefacto y clones desechables. Nunca se altera el bundle aprobado ni se desconfía una clave del sistema de uso normal para fabricar una falla.

## Aprobación QA

Registrar responsable, fecha, ventana, referencia del cambio, IDs de jobs DEV, SHA Git, SHA-256 de lote y resultado funcional. En QA se exige el mismo artefacto; cualquier modificación abre otro ciclo DEV.

La aceptación requiere todos estos resultados:

- Transacción exacta del manifiesto, sin RPMs adicionales de un repositorio remoto.
- RPMDB final equivalente entre DEV y QA para ese lote.
- Kernel esperado activo después del reinicio autorizado.
- Servicios críticos y prueba de aplicación correctos.
- Evidencia conservada fuera de la VM y recuperación practicable.

## Registro de ejecución

El registro de cambio debe incluir `fecha`, `ambiente`, `revision_git`, `sha256_lote`, `huella_rpm_antes`, `huella_rpm_despues`, `snapshot`, `job_id`, `aprobacion`, `prueba_funcional` y `resultado`. No se almacenan contraseñas, claves privadas, tokens ni archivos de configuración con credenciales en las evidencias publicadas.

## Estado de esta entrega

Se incluyen código, controles, casos offline y procedimientos. La ejecución real del parcheo, la prueba de recuperación y la promoción mediante AAP se mantienen como **pendientes** hasta obtener esos registros. La conectividad del laboratorio es una condición de entrada, no una prueba de que el nuevo motor de lotes ya haya instalado paquetes.

