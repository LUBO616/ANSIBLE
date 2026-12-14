# Método de ingeniería

## Ciclo de cambio

1. **Definir.** Objetivo, responsable, sistemas incluidos, ventana y criterio de éxito.
2. **Observar.** Comprobar conectividad, identidad, capacidad, servicios y línea base.
3. **Preparar.** Fijar revisión de código, artefactos y recuperación verificable.
4. **Ejecutar en DEV.** Autorizar el alcance y registrar el identificador de ejecución.
5. **Evaluar.** Comparar el resultado técnico y funcional con el criterio de aceptación.
6. **Promover a QA.** Usar los mismos artefactos con aprobación independiente.
7. **Cerrar.** Publicar un resumen revisado, documentar desviaciones y mantener los datos sensibles fuera de Git.

## Estados de un proyecto

| Estado | Evidencia necesaria |
|---|---|
| Diseñado | Objetivo, entradas, salidas, límites y recuperación |
| Implementado | Código y documentación completos para el alcance declarado |
| Verificado localmente | Sintaxis y pruebas reproducibles sobre código o datos sintéticos |
| Validado en DEV | Ejecución real, revisión de código, artefacto, resultado y validación funcional |
| Validado en QA | Promoción del mismo cambio y aprobación registrada |

La verificación local no implica validación contra las plataformas del laboratorio. Cada proyecto delimita las dependencias de su ambiente. Un ejemplo de configuración se identifica como ejemplo; los logs ficticios no se presentan como evidencia real.

## Control del cambio

Un registro mínimo contiene `id_cambio`, responsable, ambiente, inventario, revisión de Git, hash del artefacto, inicio/fin con zona horaria, aprobador, resultados y referencia de recuperación. Los secretos se referencian por nombre de credencial, sin copiar sus valores.

DEV y QA deben ser comparables. Si la línea base diverge, se prepara y evalúa un plan nuevo. Congelar una rama de Git no congela los repositorios RPM ni las imágenes de contenedor: cada tipo de artefacto necesita su identidad inmutable.

## Cómo medir

- Inventario: sistemas consultados y sistemas sin respuesta.
- Configuración: elementos conformes y desviaciones detectadas.
- Parches: avisos de seguridad, paquetes y versiones; no equiparar paquetes a CVE.
- Disponibilidad: prueba funcional antes/después y duración de la interrupción.
- Recuperación: punto recuperado, duración y datos perdidos frente al objetivo.

Las mediciones se publican después de ejecutarse. Cifras de ejemplo, pruebas unitarias y resultados del laboratorio se mantienen identificados por separado.

## Cierre y reversión

Detener una operación si cambia el alcance, falla una verificación de identidad o falta el artefacto aprobado. La reversión es específica de cada proyecto. Un snapshot de disco conserva un estado anterior del almacenamiento, mientras que un respaldo independiente permite afrontar la pérdida del origen. Las aplicaciones con datos requieren criterios de consistencia y aceptación propios.
