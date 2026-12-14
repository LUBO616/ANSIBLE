# Runbook de ejecución

## Condiciones de entrada

Los objetivos son DEV y QA de laboratorio, con SSH y sudo comprobados, SELinux activo, reloj sincronizado y una línea base de paquetes equivalente. Debe existir un snapshot frío de cada VM, consultado en Proxmox antes de la ventana. La referencia escrita en una variable no demuestra por sí sola que el snapshot exista.

El adaptador requiere `/usr/bin/python3` 3.11+ y la API `python3-dnf` de DNF4. En EL10 se utiliza Python 3.12. Si falta una dependencia, se prepara una nueva línea base y se vuelve a tomar el snapshot; el precheck no la instala de forma implícita. El usuario de conexión puede ser `admin`; la credencial de sudo permanece fuera de Git.

Todos los comandos Ansible de este documento se ejecutan desde la raíz del repositorio. El inventario y las variables operativas se mantienen en archivos `*.local.yml` excluidos de Git.

## 1. Evaluar DEV y QA

```bash
ansible-playbook -i inventario.local.yml proyectos/p003-parcheo-seguridad/playbooks/01-precheck.yml --limit p003_dev -e '{"ambiente":"dev"}' --ask-become-pass
ansible-playbook -i inventario.local.yml proyectos/p003-parcheo-seguridad/playbooks/01-precheck.yml --limit p003_qa -e '{"ambiente":"qa"}' --ask-become-pass
```

La huella de listado RPM del precheck debe coincidir entre ambos. Esa huella se calcula sobre líneas de texto; el manifiesto posterior usa JSON canónico y por tanto tiene un digest distinto. No se comparan directamente ambos tipos de digest.

Resolver cualquier unidad fallida, error de RPMDB o falta de espacio antes de continuar. Los umbrales predeterminados son 5 GiB libres en `/` y 350 MiB en un `/boot` separado; son mínimos iniciales y pueden aumentarse según el tamaño del lote. La herramienta verifica además espacio para extraer los RPMs, y RPM realiza su comprobación de espacio de transacción.

## 2. Preparar un lote nuevo en DEV

Confirmar los IDs de repositorios habilitados con `dnf repolist`. En Rocky suelen existir `baseos` y `appstream`; RHEL usa sus propios IDs de suscripción. El ejemplo siguiente corresponde a una configuración Rocky y debe coincidir con los IDs realmente presentes.

```bash
ansible-playbook -i inventario.local.yml proyectos/p003-parcheo-seguridad/playbooks/00-preparar-lote.yml --limit p003_dev -e '{"ambiente":"dev","autorizar_preparacion":true,"p003_lote_id":"P003-L001","p003_repos":["baseos","appstream"]}' --ask-become-pass
```

La salida incluye `sha256`, cantidad de paquetes a instalar/retirar y ruta del bundle. Copiar esos valores al registro del cambio. No se genera un lote vacío si no existen actualizaciones de seguridad resolubles. Ante ese caso, revisar updateinfo y los repositorios para distinguir ausencia de avisos de metadatos incompletos.

En DEV, revisar el manifiesto con el hash real emitido:

```bash
sudo /usr/bin/python3 /var/lib/p003/bin/lote.py verificar --archivo /var/lib/p003/artefactos/P003-L001.tar.gz --lote P003-L001 --sha256 SHA256_DEL_LOTE --manifiesto
```

`SHA256_DEL_LOTE` representa el digest emitido por la preparación. La CLI rechaza ese texto de ejemplo hasta sustituirlo por 64 caracteres hexadecimales reales. Conservar el artefacto y la revisión de código aprobada juntos en el registro del cambio.

## 3. Distribuir exactamente el mismo archivo

Hay dos opciones operativas:

**Almacén HTTPS.** Publicar el bundle en un repositorio de artefactos con acceso controlado y TLS confiable. Ejecutar `00-distribuir-lote.yml` en cada ambiente usando `autorizar_descarga: true`, `p003_lote_url`, `p003_lote_id` y `p003_lote_sha256`. Los headers de autenticación, si se necesitan, se inyectan mediante una credencial AAP en `p003_cabeceras_artefactos`; no se incluyen en Git.

**Transferencia privada del laboratorio.** Preparar una copia legible solo por el operador, transferirla por SCP/SFTP y colocarla en QA con propietario root. Por ejemplo, en DEV:

```bash
sudo install -m 0600 -o admin -g admin /var/lib/p003/artefactos/P003-L001.tar.gz /home/admin/P003-L001.tar.gz
```

Después de transferir esa misma copia por SSH a QA, en QA:

```bash
sudo install -d -o root -g root -m 0700 /var/lib/p003/artefactos
sudo install -o root -g root -m 0600 /home/admin/P003-L001.tar.gz /var/lib/p003/artefactos/P003-L001.tar.gz
sudo sha256sum /var/lib/p003/artefactos/P003-L001.tar.gz
```

No se copia la clave privada del controlador a los nodos. El bundle no se guarda en el directorio de trabajo efímero de un Execution Environment como único respaldo. Las copias de transferencia se retiran después de confirmar la conservación del artefacto aprobado.

## 4. Registrar el cambio

Copiar [cambio.ejemplo.yml](../variables/cambio.ejemplo.yml) a `cambio.local.yml` y completar:

| Variable | Regla |
|---|---|
| `ambiente` | `dev` o `qa`, coincidente con inventario y límite |
| `autorizar_cambios` | Booleano YAML `true` después de aprobar la ventana |
| `id_cambio` | Referencia propia, sin espacios ni rutas |
| `revision_esperada` | SHA Git completo de 40 caracteres, obtenido con `git rev-parse HEAD` |
| `p003_lote_id` | ID emitido en la preparación |
| `p003_lote_sha256` | SHA-256 del archivo completo, aprobado por un canal confiable |
| `p003_snapshot_previo` | `110:nombre_snapshot` en DEV; `111:nombre_snapshot` en QA según inventario |
| `aprobacion_dev` | En QA, referencia del registro de aprobación y resultados de DEV |
| `autorizar_reinicio` | Booleano independiente para la ventana de reinicio |

El hash se conserva sin cambios entre DEV y QA. Si se requiere modificar un paquete, se prepara otro lote y se repite la validación DEV. En CLI se ejecuta desde el commit aprobado; en AAP se exige que `awx_project_revision` coincida con `revision_esperada`.

## 5. Aplicar y validar DEV

```bash
ansible-playbook -i inventario.local.yml proyectos/p003-parcheo-seguridad/playbooks/02-parcheo-seguridad.yml --limit p003_dev -e @cambio.local.yml --ask-become-pass
ansible-playbook -i inventario.local.yml proyectos/p003-parcheo-seguridad/playbooks/04-postcheck.yml --limit p003_dev -e @cambio.local.yml --ask-become-pass
```

La aplicación no habilita repositorios remotos ni vuelve a consultar paquetes `latest`. Conserva un recibo JSON en `/var/lib/p003/evidencias`. El postcheck inicial confirma paquetes y servicios; las pruebas de una aplicación deben añadirse según su protocolo y sus criterios funcionales.

Con `autorizar_reinicio: true` y dentro de la ventana:

```bash
ansible-playbook -i inventario.local.yml proyectos/p003-parcheo-seguridad/playbooks/03-reinicio-controlado.yml --limit p003_dev -e @cambio.local.yml --ask-become-pass
ansible-playbook -i inventario.local.yml proyectos/p003-parcheo-seguridad/playbooks/04-postcheck.yml --limit p003_dev -e @cambio.local.yml -e '{"p003_exigir_kernel_actual":true}' --ask-become-pass
```

El reinicio exige la RPMDB final del lote y después comprueba el kernel-core más reciente instalado. No se reinicia en respuesta automática a un simple código de retorno de `needs-restarting`.

## 6. Promover a QA

La aprobación debe identificar el mismo SHA Git y el mismo SHA-256 del artefacto probados en DEV. Revisar nuevamente el snapshot de QA. Crear `cambio-qa.local.yml` con `ambiente: qa`, la referencia de snapshot de QA y `aprobacion_dev`; conservar el lote y sus digests.

Ejecutar precheck, aplicación, reinicio autorizado y postcheck sobre `--limit p003_qa`, usando las mismas rutas de playbooks. La coincidencia del conjunto inicial de paquetes se comprueba automáticamente. Una diferencia detiene la promoción; no se corrige con un `dnf update` general.

## Cierre y limpieza operativa

Guardar jobs AAP, revisión, hashes, manifiesto, pruebas funcionales y decisión final. Revisar nuevos avisos de seguridad como una consulta distinta: los repositorios pueden haber publicado avisos después del lote. Retener el bundle y los snapshots conforme a la política del laboratorio; eliminar snapshots o RPMs requiere una decisión de retención posterior, separada del parcheo.

Los playbooks de preparación, aplicación y reinicio rechazan `--check` para evitar confundir una simulación con evidencia de transacción. Para revisión sin instalar se usan `01-precheck.yml`, `lote.py verificar` y la inspección del manifiesto.

