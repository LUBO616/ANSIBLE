# Diseño técnico

## Separación de responsabilidades

La automatización mantiene tres identidades: revisión Git del código, SHA-256 del artefacto y referencia del cambio. AAP controla quién puede ejecutar o aprobar; el manifiesto controla qué puede instalarse.

En CLI, `--revision` registra el SHA declarado y valida su formato; no inspecciona un checkout remoto. El operador debe ejecutar desde el commit aprobado. En AAP la guarda compara ese valor con `awx_project_revision`, suministrado por el trabajo.

Preparar el lote en DEV antes de parchearlo evita añadir una VM obligatoria. También puede utilizarse un clon de preparación, siempre que tenga exactamente la misma RPMDB y plataforma que los destinos. Los hostnames, direcciones y claves SSH no forman parte de la huella de paquetes.

## Resolución de seguridad

La herramienta usa la API pública de DNF4 con filtro `security`. Resuelve con `best=true`, sin dependencias débiles y sin permitir borrados adicionales para resolver conflictos. Descarga el conjunto resultante y no ejecuta la transacción durante la preparación. Las dependencias necesarias pueden incluir paquetes sin un aviso de seguridad propio. El filtro no equivale a seleccionar únicamente CVEs ni garantiza mantener una versión menor del sistema. Véase [DNF: API Base](https://dnf.readthedocs.io/en/latest/api_base.html).

La selección está limitada a los IDs de repositorios proporcionados. Se exige disponibilidad de esos repositorios y verificación GPG. Las claves del proveedor deben estar previamente confiadas en RPM; la herramienta no importa claves ni modifica sus políticas. La preparación no carga plugins de DNF: una instalación que dependa de un plugin para generar repositorios o aplicar restricciones debe validarse antes de adoptar este adaptador.

## Contrato del manifiesto

| Campo | Contenido |
|---|---|
| `esquema` / `proyecto` | Versión del contrato e identidad P003 |
| `lote` | Identificador único `P003-...` |
| `plataforma` | Distribución, versión base y arquitectura |
| `repositorios` | IDs usados en la preparación |
| `politica` | Opciones de selección y firma |
| `linea_base.paquetes` | Todas las NEVRAs instaladas, incluido el epoch |
| `linea_base.sha256` | Huella del JSON canónico de la lista anterior |
| `transaccion.instalar` / `retirar` | Conjuntos exactos del plan |
| `archivos` | Ruta, NEVRA, tamaño, SHA-256 y repo de cada RPM |

NEVRA identifica **Name, Epoch, Version, Release y Architecture**. No se sustituye por el nombre del paquete, una etiqueta `latest` o la versión del kernel en ejecución.

El SHA-256 externo del `tar.gz` se fija al aprobar el lote. Cambiar el manifiesto y recalcular sus hashes internos no permite usar el mismo hash aprobado. El digest identifica bytes; la confianza procede del canal de aprobación, los permisos del almacén de artefactos y las claves RPM del proveedor. No constituye por sí mismo una firma de autor.

## Aplicación local

1. Validar autorizaciones, revisión, cambio y snapshot.
2. Verificar checksum externo, rutas, tamaños y hashes internos.
3. Comparar la RPMDB actual con la línea base.
4. Comprobar cabeceras NEVRA y firmas de los RPMs.
5. Resolver exclusivamente con RPMDB y los RPMs locales, sin cargar repositorios remotos.
6. Comparar los conjuntos de instalación y retirada con el plan.
7. Ejecutar la transacción y comprobar el conjunto final completo.

Un lote ya aplicado devuelve `cambiado=false` únicamente si la RPMDB coincide exactamente con el resultado esperado. Una diferencia por instalación manual, parcheo externo o recuperación parcial produce error. La comparación es deliberadamente estricta para un laboratorio DEV/QA construido desde la misma base.

La resolución y la aplicación usan `installonly_limit=0` para conservar kernels anteriores y evitar purgas incidentales. El espacio de `/boot` debe revisarse antes de cada ventana; no existe una limpieza automática de kernels. Esta política se limita a cada instancia de DNF abierta por la herramienta y no reescribe `/etc/dnf/dnf.conf`. Referencia: [configuración de DNF](https://dnf.readthedocs.io/en/latest/conf_ref.html).

## Alcance y límites prácticos

- DNF5, Fedora, Debian, Windows y arquitecturas distintas de x86_64 quedan fuera de este adaptador.
- Las transacciones modulares complejas, repositorios externos y plugins requieren una prueba de compatibilidad específica.
- Conservar los RPMs permite promover el lote aunque un mirror cambie. Para reconstruirlo posteriormente también deben conservarse los metadatos y repositorios de origen mediante snapshots de repositorio.
- El bundle no puede garantizar identidad de archivos de configuración, datos de aplicaciones o estado de bases de datos. Las pruebas funcionales y el respaldo de datos cubren esas dimensiones.
- Ningún snapshot local sustituye a un respaldo independiente del almacenamiento del hipervisor.
- No deben coexistir otro trabajo P003 ni una operación manual de paquetes en el mismo host durante la ventana. AAP debe desactivar ejecuciones simultáneas.

## Manejo del fallo

Se rechazan archivos extra, enlaces simbólicos, rutas fuera del lote, campos ambiguos y transacciones distintas. El código no recurre a `dnf update` ni a otro mirror si falta un RPM. Un fallo durante RPM puede dejar cambios parciales; se conserva el evento de AAP y se evalúa recuperación. No se etiqueta ese resultado como “sin cambios”.

