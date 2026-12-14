# P009 · Consumo protegido de secretos en Vault

**Estado:** integración de referencia implementada; validación con el Vault del laboratorio pendiente.

## Objetivo

Comprobar que una automatización puede leer una versión determinada de un secreto KVv2 con una identidad de alcance limitado, validando TLS y sin imprimir sus valores. El playbook revisa la política del token, rechaza tokens root, consulta una versión explícita y verifica campos obligatorios. La evidencia contiene únicamente el resultado, la versión y el número de campos validados.

El recorrido es **credencial AAP → entorno del Execution Environment → API HTTPS de Vault → validación en memoria**. No se escriben secretos en archivos, artefactos de AAP o Git. Las tareas que procesan la respuesta usan `no_log` y las variables de respuesta se vacían al finalizar.

## Preparación de Vault

Un administrador debe habilitar y configurar el montaje KVv2, crear el secreto de prueba y emitir una identidad con la política incluida en `vault/politica-lectura.hcl`. El archivo representa un alcance mínimo de ejemplo, no se aplica automáticamente. Ajustar las dos rutas en conjunto con las variables del proyecto. Un token de corta duración debe tener solo los permisos requeridos.

La inicialización del servidor, claves de unseal, claves de CA y tokens root pertenecen a procedimientos de administración separados y nunca se incorporan al proyecto.

## Entradas

| Entrada | Ubicación | Descripción |
| --- | --- | --- |
| `VAULT_ADDR` | Entorno | URL HTTPS sin barra final. |
| `VAULT_TOKEN` | Credencial secreta | Token de lectura; no se incluye en comandos. |
| `VAULT_CACERT` | Entorno | Ruta a la CA PEM accesible desde el ejecutor. |
| `p009_montaje` | YAML | Montaje KVv2, por ejemplo `kv-lab`. |
| `p009_ruta` | YAML | Ruta lógica dentro del montaje. |
| `p009_version` | YAML | Número entero de versión a consultar. |
| `p009_campos_requeridos` | YAML | Campos de texto no vacíos que debe contener el secreto. |

El endpoint KVv2 incluye `/data/`; no es intercambiable con KVv1. La CA del transporte debe validar el servidor Vault, incluidos los SAN del certificado para el nombre o dirección usada.

## Ejecución

Con las variables de entorno inyectadas por el gestor de credenciales:

```bash
ansible-playbook -i inventarios/ejemplo.yml playbooks/consultar.yml -e @/ruta/privada/p009.yml
```

El trabajo no necesita credencial SSH porque corre en el ejecutor. Aun con `--check` realiza las consultas GET para verificar el acceso; no modifica el secreto. Es preferible ejecutar este diagnóstico como trabajo normal para registrar claramente su propósito.

## AAP

`aap/tipo-credencial.yml` contiene la definición del tipo personalizado: entradas, variables de entorno y archivo temporal para la CA. Crear el tipo y una instancia desde la administración de AAP, asignarla solo a las plantillas autorizadas y conservar la revisión SCM fija. La sección `inputs` y la sección `injectors` se pueden copiar a sus campos de configuración correspondientes; el documento completo no es un playbook.

No adjuntar dos credenciales que inyecten los mismos nombres de entorno. No utilizar variables extra para transportar el token. El siguiente proyecto presenta autenticación AppRole para operaciones de PKI.

## Validación y criterios

Probar una versión existente, una inexistente, una eliminada y un token sin permiso de lectura. Los tres casos no autorizados deben detener el trabajo. Confirmar en el registro de auditoría de Vault la operación y la identidad, sin añadir los valores del secreto al informe de evidencias.

La comprobación de campos valida disponibilidad y formato; no demuestra que una contraseña funcione contra una aplicación externa. Para integrar el secreto en un módulo consumidor, mantener `no_log` también en esa tarea y evitar devolverlo mediante `set_stats`.

## Reversión

La lectura no altera el secreto. Para retirar acceso, revocar la credencial o modificar su política desde el procedimiento administrativo autorizado. La supresión de un secreto KVv2 o sus versiones no forma parte de este proyecto.

## Referencias

- [HashiCorp: API KVv2](https://developer.hashicorp.com/vault/api-docs/secret/kv/kv-v2).
- [HashiCorp: API de tokens](https://developer.hashicorp.com/vault/api-docs/auth/token).
- [Red Hat: tipos de credenciales personalizados](https://docs.redhat.com/en/documentation/red_hat_ansible_automation_platform/2.6/secure-assembly_controller_custom_credentials).
