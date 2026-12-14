# Capacidad y recuperación en Proxmox

## Interpretación del thin provisioning

Un thin volume puede anunciar una capacidad mayor que sus bloques físicos ocupados. La suma de los tamaños virtuales no indica por sí sola que el pool esté lleno. Para operar se revisan `Data%`, `Meta%`, espacio libre del VG, estado del thin pool y crecimiento esperado de snapshots.

En la línea base registrada, `local-lvm` tenía aproximadamente 17.30 % de uso después de los snapshots de DEV/QA; `concert-ssd`, 11.28 %; `vm-storage`, 0 % de datos asignados. Son observaciones históricas, no métricas en tiempo real.

```bash
pvesm status
lvs -a -o vg_name,lv_name,lv_size,data_percent,metadata_percent,lv_attr,seg_monitor
vgs -o vg_name,vg_size,vg_free
dmsetup status --target thin-pool
lvmconfig --type full activation/thin_pool_autoextend_threshold activation/thin_pool_autoextend_percent
```

`thin_pool_autoextend_threshold=100` desactiva la extensión automática. Que un pool esté monitorizado no garantiza espacio para ampliarlo. El porcentaje de ampliación se compara con el espacio libre real del VG; por ejemplo, ampliar un pool de unos 320 GiB en 20 % requiere aproximadamente 64 GiB, más que una reserva de 16 GiB. No modificar umbrales sin calcular capacidad y probar alertamiento.

## Snapshot y respaldo

Un snapshot conserva bloques en el mismo almacenamiento. Es útil para volver a una línea base, pero depende de la disponibilidad de ese pool. Un respaldo se guarda en otro destino y requiere una prueba de restauración. Documentar consistencia de aplicaciones, retención, espacio y verificación de copia.

Los snapshots fríos `aap-base-20261211` y `p003-base-20261214` corresponden a momentos concretos. El de AAP es anterior a ajustes posteriores de red e inventarios; debe identificarse como esa versión de la plataforma. No restaurarlo como si incluyera cambios más recientes.

## Inspección antes de eliminar un recurso

Comparar configuraciones de VMs y contenedores, snapshots, volúmenes adjuntos y no utilizados, respaldos, jobs y referencias de almacenamiento. Una coincidencia numérica de VMID no demuestra propiedad de datos. Las eliminaciones se realizan sobre una lista revisada de identificadores completos; no se incluyen procedimientos masivos de destrucción en este repositorio.

## Ante errores de E/S

Conservar logs, mapear serial/WWN/PVID y relaciones del dispositivo antes de reactivar. Un cambio de `/dev/sdc` a `/dev/sdd` no identifica otro disco por sí mismo. No ejecutar `pvcreate`, `mkfs` ni reparar metadatos de un pool activo como respuesta genérica a un error de I/O.

Fuentes: [guía de administración de Proxmox](https://pve.proxmox.com/pve-docs/pve-admin-guide.html), [LVM thin provisioning](https://man7.org/linux/man-pages/man7/lvmthin.7.html). Datos históricos: [bitácora](bitacora.md).
