# P012 · Aprovisionamiento Proxmox

Clonación completa de una plantilla QEMU a un VMID explícito. La operación crea una VM apagada, con arranque automático deshabilitado y protección contra eliminación.

**Estado:** implementación de referencia; validación con la API y permisos del laboratorio pendiente.

## Contrato operativo

La plantilla debe estar marcada como template y preparada para generar identidad nueva: hostname, machine-id, claves SSH e IP. Se excluyen los IDs permanentes 100–103 y los nodos 110–111. El VMID destino debe ser libre en todo el clúster; no se reutiliza ni se elimina una VM existente.

El token API requiere permisos de auditoría, clonación del origen, asignación de la VM destino y asignación de espacio en el storage elegido. Las ACL y la separación de privilegios del token se validan con la versión del nodo. Usar una cuenta dedicada; no entregar credenciales root.

## Ejecución

Variables en variables.example.yml. Guardar una copia privada y ajustar nodo, storage, plantilla y VMID. La CA de Proxmox debe estar incorporada al trust store del runtime; si se usa una IP, debe estar incluida en el SAN del certificado.

```bash
read -r -p 'ID del token (usuario@realm!nombre): ' PVE_TOKEN_ID
read -r -s -p 'Secreto del token: ' PVE_TOKEN_SECRET
export PVE_TOKEN_ID PVE_TOKEN_SECRET
ansible-playbook playbooks/clonar.yml -e @/ruta/privada/proxmox.yml -e '{"autorizar_cambios":true}'
unset PVE_TOKEN_SECRET PVE_TOKEN_ID
```

En AAP, una credencial personalizada inyecta PVE_TOKEN_ID y PVE_TOKEN_SECRET al entorno del EE. Esta plantilla usa localhost y no necesita acceso SSH al hipervisor. No ejecutar en modo check: las consultas y la clonación constituyen una operación explícita con verificaciones secuenciales.

## Verificación y fallos

El playbook comprueba disponibilidad, espera el UPID de la clonación, exige exitstatus OK y confirma que la VM sigue apagada. La comprobación de VMID no es una reserva: una carrera se resuelve por el rechazo del servidor, nunca sobrescribiendo una VM.

No se repite automáticamente el POST. Si se pierde la respuesta o vence el tiempo de espera, revisar primero la tarea y el VMID en Proxmox. Un reintento ciego podría confundir una operación en curso con un fallo.

## Recuperación

Un clon completo es independiente del origen. Ante un problema, mantenerlo apagado y consultar sus discos y tareas. La eliminación no forma parte de este proyecto; requiere identificar el clon concreto y retirar su protección de forma deliberada. No se ejecutan comandos de LVM ni limpieza global.

## Referencias

- [API Viewer oficial Proxmox VE](https://pve.proxmox.com/pve-docs/api-viewer/index.html).
- [Implementación oficial de la API QEMU](https://github.com/proxmox/qemu-server/blob/master/src/PVE/API2/Qemu.pm).
- [Ansible URI: validación TLS y redirecciones](https://docs.ansible.com/projects/ansible/latest/collections/ansible/builtin/uri_module.html).
