# P018 · Remediación puntual de seguridad

Ciclo de auditoría, corrección y reversión de permisos en dos archivos de configuración Linux. La política es explícita y acotada; no se ejecutan remediaciones masivas generadas por un perfil de cumplimiento.

**Estado:** implementación de referencia; validación sobre una VM descartable pendiente.

## Política de laboratorio

| Archivo | Propiedad esperada | Modo |
|---|---|---|
| /etc/ssh/sshd_config | root:root | 0600 |
| /etc/crontab | root:root | 0644 |

Ambos deben existir como archivos regulares, sin enlaces. Una instalación sin crontab requiere revisar el alcance antes de usar este proyecto; el playbook no instala cron para satisfacer la política.

Esta política local no equivale a una certificación CIS, STIG u OpenSCAP. P008 produce la auditoría de cumplimiento; aquí se remedia un conjunto concreto después de evaluar su impacto.

## Ejecución

Usar una credencial Machine con sudo. Todos los comandos se ejecutan desde esta carpeta:

```bash
ansible-playbook -i /ruta/privada/inventario.yml playbooks/01-auditar.yml --ask-become-pass
ansible-playbook -i /ruta/privada/inventario.yml playbooks/02-corregir.yml --ask-become-pass -e '{"autorizar_cambios":true,"id_cambio":"LAB-P018-001"}'
ansible-playbook -i /ruta/privada/inventario.yml playbooks/01-auditar.yml --ask-become-pass
```

En AAP, crear plantillas separadas de auditoría, corrección y reversión. La corrección utiliza serial=1 y detiene la ejecución en caso de error. El permiso de ejecutar la plantilla de corrección pertenece al operador del cambio; auditoría puede asignarse a un rol de consulta.

## Captura y reversión

Antes de cambiar se conservan modo, UID, GID y SHA256 en /var/lib/ansible-lab/p018/previo.json, propiedad root y modo 0600. La primera captura se mantiene durante todo el ejercicio. Si cambia el contenido de un archivo, el proyecto exige revisión en vez de restaurar permisos contra una versión diferente.

```bash
ansible-playbook -i /ruta/privada/inventario.yml playbooks/03-revertir.yml --ask-become-pass -e '{"autorizar_cambios":true,"autorizar_reversion":true}'
```

La reversión puede recuperar permisos menos restrictivos; requiere aprobación específica. El registro no se elimina automáticamente. Para iniciar otro ejercicio, archivar ese registro después de verificar la línea base deseada.

## Validación

Comprobar modos y propietarios, acceso administrativo, contenido SHA256 sin cambios y segunda aplicación sin cambios de permisos. No se reinicia sshd ni cron y no se edita su configuración. El mecanismo rescue intenta volver al estado inmediatamente anterior si falla la corrección, pero su resultado también debe revisarse: un error de almacenamiento puede impedir la propia reversión.

## Referencias

- [Ansible stat: metadatos, enlaces y sumas](https://docs.ansible.com/projects/ansible/latest/collections/ansible/builtin/stat_module.html).
- [Ansible file: propietarios y permisos](https://docs.ansible.com/projects/ansible/latest/collections/ansible/builtin/file_module.html).
- [Ansible: manejo de errores en bloques](https://docs.ansible.com/projects/ansible/latest/playbook_guide/playbooks_blocks.html).
