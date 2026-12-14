# P007 · Endurecimiento Linux de alcance controlado

**Estado:** implementación de referencia; aplicación y retorno pendientes en laboratorio.

## Alcance

El proyecto separa una auditoría de SSH, SELinux y firewalld de una modificación limitada a cuatro parámetros del kernel:

| Parámetro | Valor | Propósito |
| --- | --- | --- |
| `kernel.kptr_restrict` | `2` | Restringir exposición de direcciones del kernel. |
| `kernel.dmesg_restrict` | `1` | Restringir acceso no privilegiado al registro del kernel. |
| `fs.protected_hardlinks` | `1` | Aplicar protecciones sobre creación de enlaces duros. |
| `fs.protected_symlinks` | `1` | Aplicar protecciones sobre seguimiento de enlaces en directorios compartidos. |

Estos controles reducen una parte de la superficie del sistema. No constituyen un perfil CIS completo ni acreditan cumplimiento. El proyecto conserva la política actual de SSH, SELinux y firewall; su revisión es informativa. Una modificación de acceso remoto requiere un cambio independiente con consola disponible y una segunda sesión de verificación.

## Requisitos

Linux de la familia Red Hat, `sysctl`, `sshd`, Python 3, SSH, sudo y SELinux en modo enforcing. Los cuatro parámetros deben existir. Las evidencias de retorno se guardan en `/var/lib/ansible-lab/p007/<cambio_id>/estado-anterior.json` con permisos `0600` dentro de un directorio `0700`.

La consulta de parámetros puede realizarse antes de aprobar el cambio:

```bash
ansible-playbook -i /ruta/privada/inventario.yml playbooks/auditar.yml --limit nodo_dev
```

## Aplicación

Copiar `variables/ejemplo.yml` a un archivo privado y asignar un identificador de cambio único. `autorizar_cambios` debe ser un booleano YAML; el texto `"true"` no se acepta como autorización.

```bash
ansible-playbook -i /ruta/privada/inventario.yml playbooks/aplicar.yml --limit nodo_dev -e @/ruta/privada/p007.yml -e '{"autorizar_cambios": true}' --check --diff
ansible-playbook -i /ruta/privada/inventario.yml playbooks/aplicar.yml --limit nodo_dev -e @/ruta/privada/p007.yml -e '{"autorizar_cambios": true}'
```

Antes de escribir, el playbook captura los valores efectivos y el archivo anterior. No permite sobrescribir el respaldo de un identificador ya utilizado. La aplicación se limita a `90-ansible-lab.conf`; no carga todos los archivos de `sysctl.d`. Si la aplicación o el postcheck falla, intenta restablecer el estado capturado y deja el trabajo fallido para revisión.

Un cambio de parámetros puede afectar herramientas de diagnóstico que dependan de permisos anteriores. La prueba debe incluir tanto el comportamiento esperado como las herramientas de operación utilizadas en el laboratorio.

## Reversión

```bash
ansible-playbook -i /ruta/privada/inventario.yml playbooks/revertir.yml --limit nodo_dev -e @/ruta/privada/p007.yml -e '{"autorizar_cambios": true}'
```

El manifiesto debe corresponder al mismo activo y cambio. Se recupera el archivo previo, o se elimina el archivo del proyecto si antes no existía; después se restituyen únicamente los cuatro valores capturados. No se eliminan los manifiestos para conservar trazabilidad.

## AAP y validación

Crear tres plantillas: auditar, aplicar y revertir. Las dos últimas requieren aprobación, credencial sudo, inventario acotado y revisión SCM fija. Ejecutar en DEV antes de QA. Registrar valores anteriores, posteriores y restaurados, resultado funcional y trabajo AAP. Probar también el rechazo de una ejecución sin autorización y el rechazo de un identificador de cambio repetido.

La precedencia de archivos `sysctl.d` puede producir otros valores tras reiniciar. Revisar las configuraciones de mayor prioridad y validar la persistencia durante una ventana de reinicio aprobada; este proyecto no reinicia el sistema.

## Referencias

- [Linux: parámetros de kernel](https://www.kernel.org/doc/html/latest/admin-guide/sysctl/kernel.html).
- [Linux: parámetros de sistemas de archivos](https://www.kernel.org/doc/html/latest/admin-guide/sysctl/fs.html).
- [Ansible: bloques y recuperación de errores](https://docs.ansible.com/ansible/latest/playbook_guide/playbooks_blocks.html).
