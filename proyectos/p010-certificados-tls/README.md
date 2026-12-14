# P010 · Certificados TLS con clave local y Vault PKI

**Estado:** implementación de referencia; emisión real e integración con un servicio pendientes de laboratorio.

## Objetivo y diseño

Emitir un certificado de servidor conservando la clave privada en el destino. OpenSSL genera la clave RSA de 3072 bits y la solicitud CSR; únicamente la CSR viaja a Vault. El rol PKI firma la solicitud y el playbook verifica cadena, nombre DNS, vigencia y correspondencia entre la clave y el certificado.

```mermaid
sequenceDiagram
  participant E as Ejecutor AAP
  participant N as Nodo destino
  participant V as Vault PKI
  E->>V: AppRole y rol de firma
  E->>N: Generar clave local y CSR
  N-->>E: CSR pública
  E->>V: Firmar CSR con TTL acotado
  V-->>E: Certificado y cadena
  E->>N: Guardar y verificar material
  E->>V: Revocar sesión temporal
```

La salida queda en preparación bajo `/etc/pki/ansible-lab/<emision_id>/`. El proyecto no cambia el certificado activo de una aplicación, no reinicia servicios y no crea una CA automáticamente. El despliegue y retorno del servicio deben ejecutarse en una integración posterior con su propio postcheck.

## Requisitos

Destino Linux con SSH, sudo, Python 3 y OpenSSL compatible con `-addext`, `-checkhost` y `-checkend`. En Vault deben existir un montaje PKI con emisor válido, el rol de firma y un AppRole con alcance limitado. El ejecutor debe poder verificar por HTTPS la identidad de Vault mediante su CA de transporte.

Los archivos de `vault/` contienen ejemplos de política, rol PKI y configuración AppRole para revisión administrativa. No incluyen material secreto ni crean automáticamente esos objetos. Ajustar los dominios autorizados y los nombres de montaje en conjunto. El rol del ejemplo admite únicamente subdominios de `lab.example.invalid`, rechaza comodines y limita el TTL a 24 horas.

El rol PKI debe tener `generate_lease=false`: así la revocación de la sesión temporal no revoca el certificado mediante un lease asociado. La revocación del certificado por su número de serie sigue siendo una operación administrativa separada.

## Entradas

| Entrada | Uso |
| --- | --- |
| `autorizar_cambios` | Booleano obligatorio `true` para emitir. |
| `p010_emision_id` | Identificador nuevo; no se sobrescriben directorios existentes. |
| `p010_nombre_comun` | DNS específico del destino; también se incluye como SAN. |
| `p010_montaje` / `p010_rol` | Montaje PKI y rol de firma. |
| `p010_auth_montaje` | Ruta del método AppRole. |
| `p010_ttl_horas` | Entero entre 2 y 24. |
| `VAULT_ADDR` / `VAULT_CACERT` | Transporte HTTPS y CA PEM accesible en el ejecutor. |
| `VAULT_ROLE_ID` / `VAULT_SECRET_ID` | Credencial AppRole inyectada, nunca incorporada a Git. |

El playbook exige exactamente un destino por trabajo. La configuración de ejemplo usa SecretID de un solo uso; un segundo trabajo necesita un SecretID nuevo. Es necesario dimensionar su TTL para el momento real de ejecución.

## Ejecución

```bash
ansible-playbook -i /ruta/privada/inventario.yml playbooks/emitir.yml --limit web_dev -e @/ruta/privada/p010.yml -e '{"autorizar_cambios": true}'
```

No admite `--check`: autenticar y emitir son operaciones reales. Las validaciones de parámetros, aprobación, OpenSSL e identificador preceden a la emisión. La clave se genera con umask `077` y se mantiene con permisos `0600`; el directorio completo es `0700`. No se copia la clave al ejecutor.

## Evidencia y validación

El manifiesto registra el activo, identificador de emisión, DNS, serial, huella SHA256 y fechas. Los criterios son: cadena verificable, SAN correspondiente, al menos una hora de vigencia restante, parte pública coincidente con la clave local y cierre de la sesión temporal de Vault. Se exige un token AppRole con duración máxima de una hora y sin política root.

El transporte hacia Vault y la cadena del certificado emitido son relaciones de confianza distintas. `VAULT_CACERT` valida la API; `cadena.pem` verifica el certificado del servicio. La clave privada y el SecretID no forman parte de la evidencia pública.

## AAP

Crear el tipo personalizado de `aap/tipo-credencial.yml`, una credencial AppRole de corta duración y una credencial de máquina del destino. Vincular ambas a la plantilla. Mantener revisión SCM fija y aprobación previa. La definición del tipo se carga como configuración de credenciales, no como playbook. Restringir ejecución a un host e inyectar una credencial nueva para cada emisión.

## Reversión y fallas parciales

Si falla una verificación, el certificado no se activa en ningún servicio y los archivos se conservan para análisis. La sesión de Vault se revoca en un bloque `always` si la autenticación alcanzó a devolver un token. Un fallo de comunicación durante esa revocación hace fallar el trabajo; el TTL limita la vida del token restante.

Una firma puede completarse en Vault aunque se pierda la respuesta. Antes de repetir, revisar la auditoría y la lista de certificados del rol con la identidad administrativa autorizada. No asumir que una repetición sea idempotente. Para retirar un certificado emitido, revocarlo por serial según la política PKI, actualizar CRL/OCSP según corresponda y destruir la clave únicamente después de verificar que ningún servicio la utiliza.

## Referencias

- [HashiCorp: firma de CSR, roles y leases PKI](https://developer.hashicorp.com/vault/api-docs/secret/pki).
- [HashiCorp: autenticación AppRole](https://developer.hashicorp.com/vault/api-docs/auth/approle).
- [OpenSSL: req](https://docs.openssl.org/master/man1/openssl-req/).
- [OpenSSL: x509](https://docs.openssl.org/master/man1/openssl-x509/).
