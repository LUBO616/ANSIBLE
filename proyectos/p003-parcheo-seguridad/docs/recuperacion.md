# Recuperación de DEV o QA

## Criterio de activación

Detener la promoción cuando una transacción, el arranque, un servicio crítico o una prueba funcional falle. Antes de revertir, conservar la salida del job, el manifiesto, el SHA del código y el hash del lote en almacenamiento externo a la VM que se recuperará.

El mecanismo de laboratorio es volver a un snapshot frío de Proxmox. La operación revierte todos los discos incluidos en ese snapshot y descarta los cambios posteriores en ellos. Debe comprobarse el alcance de discos, snapshots y datos nuevos antes de ejecutarla. Un `dnf history undo` no se considera una recuperación completa del sistema.

## Procedimiento en Proxmox

1. Confirmar la VM objetivo: DEV o QA del proyecto. No seleccionar la VM de AAP, Vault, Concert ni otro servicio compartido.
2. Consultar `qm config VMID` y `qm listsnapshot VMID`. Confirmar nombre, disco y existencia del snapshot elegido.
3. Detener ejecuciones AAP y operaciones de paquetes sobre esa VM.
4. Apagar ordenadamente la VM y esperar estado `stopped`.
5. Revertir el snapshot aprobado y encender.
6. Revalidar SSH, sudo, SELinux, servicios y huella de paquetes.

Bloque de ejecución para una recuperación **ya aprobada**, usando la VM DEV de referencia:

```bash
P003_VM_ID=110
P003_SNAPSHOT=p003-base-20261214
qm config "$P003_VM_ID"
qm listsnapshot "$P003_VM_ID"
```

Tras confirmar visualmente el snapshot y la conservación de evidencia:

```bash
if [[ "$P003_VM_ID" == 110 || "$P003_VM_ID" == 111 ]]; then
  qm shutdown "$P003_VM_ID" --timeout 180 --forceStop 0
  if [[ "$(qm status "$P003_VM_ID")" == "status: stopped" ]]; then
    qm rollback "$P003_VM_ID" "$P003_SNAPSHOT" --start 0 && qm start "$P003_VM_ID"
  else
    echo 'RECUPERACION DETENIDA: la VM no esta apagada'
  fi
else
  echo 'RECUPERACION DETENIDA: VM fuera del alcance DEV/QA'
fi
```

No se utiliza `qm stop` como respuesta automática a un apagado lento. Si la VM está bloqueada, evaluar el estado desde consola antes de una intervención adicional. La opción y el comportamiento de rollback se describen en la [referencia oficial de qm](https://github.com/proxmox/pve-docs/blob/master/generated/qm.1-synopsis.adoc).

## Validación posterior

La huella de la RPMDB debe volver a la línea base del manifiesto. Las claves SSH y las credenciales deben coincidir con el estado del snapshot. Si se creó el snapshot antes de un cambio de credenciales, restaurar primero el acceso mediante consola y registrar la desviación.

El lote almacenado dentro de la VM puede desaparecer al revertir: conservar una copia externa antes de la operación. Después de recuperar, volver a distribuir el mismo artefacto permite comprobar la línea base. No reanudar el workflow desde QA hasta cerrar el incidente y aprobar una nueva ejecución DEV.

