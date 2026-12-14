# Workflow de integración Concert → AAP

## Objetivo

Una solicitud estructurada identifica el cambio, el commit y el lote inmutable. Concert coordina las llamadas al gateway de AAP; la ejecución y sus credenciales de hosts permanecen en AAP.

Este documento describe el contrato HTTP y la composición del flujo. No es un archivo de importación de Concert: el formato de exportación depende de la versión instalada y se obtiene desde su interfaz. Conservar los workflows propios exportados por separado antes de modificarlos.

## Nodos del flujo

| Nodo | Operación | Resultado exigido |
|---|---|---|
| Entrada | Recibir los ocho campos del esquema | Tipos, longitudes y ambiente válidos |
| Política | Resolver IDs desde un mapa administrado | Sin IDs de plantilla o inventario suministrados por el evento |
| Revisión | Comparar SHA con la revisión aprobada | Coincidencia exacta |
| Promoción | En QA, comprobar aprobación y evidencia DEV | Mismo commit, lote y cambio |
| Precheck API | GET plantilla, proyecto, launch e inventario | Reglas equivalentes a P017 |
| Registro | Reservar id_evento en almacén transaccional | Evento no procesado |
| Lanzamiento | POST a la plantilla permitida | HTTP 201, job numérico, ignored_fields vacío |
| Seguimiento | GET del trabajo hasta estado terminal | successful y scm_revision esperada |
| Resultado | Registrar cambio, job, commit, hash y estado | Evidencia sin secretos |

La aprobación de QA es una decisión de autorización real. Un texto libre en aprobacion_dev no acredita esa decisión por sí solo. Usar un nodo de aprobación de AAP con RBAC o el contrato firmado y comprobado de P020.

## Contrato de llamadas

Base: https://gateway-aprobado/api/controller/v2/

Consultar job_templates/ID/, projects/ID/, job_templates/ID/launch/ e inventories/ID/hosts/. Mantener TLS verificado, tiempo de espera acotado y redirecciones deshabilitadas. Authorization utiliza Bearer y una credencial secreta del conector; no se almacena el token en variables de salida.

El POST a job_templates/ID/launch/ lleva limit como host concreto y extra_vars con:

- ambiente, id_cambio, revision_esperada y autorizar_cambios=true;
- p003_lote_id, p003_lote_sha256 y p003_lote_archivo;
- p003_snapshot_previo;
- aprobacion_dev únicamente cuando corresponda a QA.

El contrato exacto se genera con preparar_solicitud.py y aap_api.payload. AAP debe tener Prompt on launch para Limit y Variables. Los playbooks rechazan una revisión de código o un lote que no corresponda a lo aprobado.

## Fallos y reintentos

Un error HTTP 401/403, de TLS o de precheck termina el flujo. Un timeout en el POST tiene resultado indeterminado: consultar los trabajos por cambio/evento antes de volver a enviarlo. No configurar reintentos automáticos del nodo de lanzamiento.

Consultar jobs/ID/ cada diez segundos durante una ventana máxima definida. failed, error y canceled bloquean la promoción. Un timeout del seguimiento no significa que el trabajo se canceló; preservar el ID.

Registrar id_evento evita la repetición de una misma petición. Una política de incidentes puede permitir otro intento con identificador diferente después de verificar que no existe un trabajo activo.

## Evidencia de aceptación

Un ensayo requiere: petición validada, registro de aprobación, trabajo AAP exitoso, commit/hash coincidentes, postcheck y ausencia de secretos en salidas. Repetir el mismo evento debe generar rechazo. Probar también firma/aprobación inválida, hash diferente y fallo DEV; ninguno debe lanzar QA.
