# P006 · Inspección y recuperación controlada

**Estado:** consulta API implementada; ejercicio de recuperación pendiente en VM de laboratorio.

## Objetivo

Separar la comprobación de un punto de recuperación de la autorización de restaurarlo. El playbook consulta el estado de una VM y su catálogo de snapshots a través de la API de Proxmox. Comprueba que exista exactamente el snapshot seleccionado y que no indique una operación incompleta. No ejecuta cambios en el hipervisor.

La existencia de un snapshot no demuestra que todos los discos de la aplicación estén incluidos, que los datos sean consistentes ni que exista un respaldo independiente. Estas comprobaciones forman parte del [procedimiento de recuperación](procedimiento.md).

## Requisitos

- Acceso HTTPS a Proxmox desde el ejecutor, con certificado verificable.
- Token API con privilegios de lectura necesarios sobre la VM, por ejemplo una asignación acotada de `PVEAuditor`. Revisar también los permisos efectivos del usuario y del token con separación de privilegios.
- VM de laboratorio, nombre del nodo y snapshot elegidos mediante el inventario operativo.
- El ejemplo usa el VMID `910`; no representa una VM existente.

## Entradas

Variables de entorno del ejecutor: `PVE_URL` sin barra final, `PVE_TOKEN_ID`, `PVE_TOKEN_SECRET` y, si la CA no está en la confianza del sistema, `PVE_CA_FILE` con la ruta del certificado CA. El token no se pasa por la línea de comandos ni se escribe en el repositorio.

Variables YAML: `p006_nodo`, `p006_vmid` de tipo entero y `p006_snapshot`. El archivo de ejemplo utiliza identificadores de documentación.

```bash
ansible-playbook -i inventarios/ejemplo.yml playbooks/inspeccionar.yml -e @/ruta/privada/p006.yml
```

El trabajo utiliza únicamente métodos GET y valida certificados TLS. Las respuestas completas se ocultan para proteger la cabecera de autenticación. El resumen revela solo VMID, nodo, estado, snapshot y resultado de inspección.

## AAP

Crear una credencial personalizada que inyecte las variables de entorno y el archivo CA al Execution Environment. La plantilla de inspección no necesita una credencial SSH ni `become`. Un nodo de aprobación puede consumir el resultado de inspección, pero el trabajo no concede por sí mismo autorización de retorno ni ejecuta `qm rollback`.

El trabajo de restauración debe ser distinto y tener credenciales de mayor privilegio separadas. Para este alcance se utiliza el procedimiento operativo manual, que permite verificar el conjunto de discos y el estado apagado antes de una acción destructiva sobre los cambios posteriores al snapshot.

## Criterios de aceptación

1. Con un token de lectura y una VM de pruebas, el catálogo responde sin exponer el token.
2. Un snapshot inexistente hace fallar la inspección.
3. Un snapshot en proceso se rechaza.
4. La prueba operativa de recuperación se realiza sobre una VM desechable con un marcador de datos conocido.
5. Se registran tiempo de recuperación, datos perdidos desde el punto seleccionado y validación funcional posterior.

## Límites y reversión

La consulta no necesita reversión. Restaurar un snapshot revierte datos posteriores y puede deshacer credenciales, configuraciones o identidades generadas desde su creación. Este proyecto no elimina VMs, volúmenes ni snapshots. No declara alta disponibilidad o recuperación ante pérdida física de almacenamiento.

## Referencias

- [Proxmox VE: API y autenticación](https://pve.proxmox.com/wiki/Proxmox_VE_API).
- [Proxmox VE: qm y snapshots](https://pve.proxmox.com/pve-docs/qm.1.html).
- [Proxmox VE: respaldos](https://pve.proxmox.com/pve-docs/chapter-vzdump.html).
