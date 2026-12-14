# Procedimiento de recuperación de una VM de laboratorio

## 1. Preparar el retorno

Registrar VMID, nodo, snapshot, revisión del proyecto, motivo, responsable y autorización. Comprobar que el respaldo independiente sea reciente y que exista una ruta de recuperación aunque falle el almacenamiento que contiene los snapshots. Un snapshot y el volumen original comparten el mismo dominio de fallo.

Verificar desde Proxmox la configuración completa de discos, volúmenes externos, EFI, TPM y cualquier disco excluido del snapshot. Revisar si aplicaciones y bases de datos estaban detenidas o correctamente quiescentes al crearlo. Un snapshot con memoria es distinto de uno solo de discos.

## 2. Inspeccionar sin modificar

En el nodo Proxmox, usando los identificadores aprobados:

```bash
ID_LAB=910
SNAPSHOT_LAB=base-laboratorio
qm config "$ID_LAB"
qm listsnapshot "$ID_LAB"
qm status "$ID_LAB"
pvesm status
```

Si el VMID no corresponde al activo aprobado o el pool presenta errores, detener el procedimiento. Las pruebas de este proyecto se realizan sobre VMs desechables.

## 3. Detener la VM

Coordinar la parada de la aplicación y solicitar un apagado limpio. Validar el resultado antes del retorno:

```bash
qm shutdown "$ID_LAB" --timeout 180 --forceStop 0
qm status "$ID_LAB"
```

Un timeout no autoriza un apagado forzado. Evaluar primero los procesos pendientes y la consistencia de datos. Conservar el registro de la incidencia y las evidencias antes de perder los cambios posteriores al snapshot.

## 4. Restaurar con una guarda explícita

La variable de autorización inicia desactivada. Solo se cambia tras aprobar la VM y el punto exactos. La comprobación del estado evita restaurar mientras la VM sigue encendida; no sustituye la revisión del alcance.

```bash
AUTORIZAR_REVERSION=NO
if [ "$AUTORIZAR_REVERSION" = SI ] && [ "$(qm status "$ID_LAB")" = 'status: stopped' ]; then
  qm rollback "$ID_LAB" "$SNAPSHOT_LAB"
else
  echo 'ABORTADO: falta autorización o la VM continúa encendida'
fi
```

Después de una restauración exitosa, ejecutar `qm config` y `qm status`, revisar el log de la tarea y arrancar deliberadamente con `qm start "$ID_LAB"`. No encender simultáneamente otra copia que conserve las mismas IP, identidades o servicios.

## 5. Validar y cerrar

Comprobar consola, IP, reloj, resolución de nombres utilizada por la aplicación, servicios, certificados y estado de los datos. Ejecutar el postcheck específico de la aplicación. Para P003, contrastar la lista de paquetes y el kernel con la evidencia anterior al parcheo; el retorno de un disco no prueba por sí solo que el proceso de negocio funcione.

Registrar los tiempos reales, el trabajo AAP relacionado, el snapshot elegido y la validación funcional. Mantener el respaldo previo hasta completar la aceptación. No borrar snapshots ni discos como parte del cierre automático.
