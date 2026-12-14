# P002 · Configuración base aditiva

**Estado:** implementación de referencia; validación de laboratorio pendiente.

## Objetivo

Establecer una identificación uniforme sin alterar cuentas, red, autenticación o repositorios. El proyecto administra dos archivos propios: un aviso en `/etc/motd.d/90-ansible-lab` y hechos locales JSON en `/etc/ansible/facts.d/ansible_lab.fact`. El segundo permite que los playbooks siguientes consulten la clasificación del activo.

La configuración es aditiva y su reversión retira únicamente estos dos archivos. La presentación del aviso depende de la configuración PAM/MOTD de la distribución; los hechos locales constituyen la interfaz verificable del proyecto.

## Requisitos y entradas

Destinos de la familia Red Hat, Python 3, SSH y `sudo`. Ansible utiliza solamente módulos incluidos en `ansible-core`. Se debe reservar el nombre `ansible_lab.fact` para este proyecto y verificar que no exista contenido ajeno en las dos rutas administradas antes de la primera ejecución.

| Variable | Ejemplo | Condición |
| --- | --- | --- |
| `autorizar_cambios` | `false` | Debe ser el booleano `true` para aplicar o retirar. |
| `p002_estado` | `present` | `present` configura; `absent` retira los archivos propios. |
| `p002_ambiente` | `dev` | Solo `dev`, `qa` o `laboratorio`. |
| `p002_identificador_activo` | `linux-lab-001` | Identificador estable, sin espacios. |
| `p002_responsable` | `Equipo de laboratorio` | Texto descriptivo sin información confidencial. |

Las variables se mantienen por host si cada activo tiene un identificador distinto. El archivo de ejemplo debe copiarse a una ubicación privada; contiene autorización desactivada.

## Aplicación

```bash
ansible-playbook -i /ruta/privada/inventario.yml playbooks/configurar.yml --limit nodo_dev -e @/ruta/privada/p002.yml -e '{"autorizar_cambios": true}' --check --diff
ansible-playbook -i /ruta/privada/inventario.yml playbooks/configurar.yml --limit nodo_dev -e @/ruta/privada/p002.yml -e '{"autorizar_cambios": true}'
```

El modo de comprobación revisa los cambios que Ansible puede predecir. La validación posterior de hechos se realiza durante la ejecución real. La cuenta utilizada para el trabajo debe tener capacidad de escritura únicamente en el alcance autorizado por la política de administración del laboratorio.

## Validación

El segundo pase debe reportar `changed=0` para las tareas de configuración si las variables no cambiaron. Consultar `ansible_local.ansible_lab` mediante `setup` y comprobar el identificador, ambiente y responsable. Los archivos deben pertenecer a `root:root`, tener permisos `0644` y carecer del bit de ejecución.

La prueba de reversión debe dejar intactos `/etc/motd`, el resto de `motd.d` y otros hechos locales.

## Reversión

```bash
ansible-playbook -i /ruta/privada/inventario.yml playbooks/configurar.yml --limit nodo_dev -e @/ruta/privada/p002.yml -e '{"autorizar_cambios": true, "p002_estado": "absent"}'
```

La eliminación de los directorios contenedores no forma parte del procedimiento porque pueden ser compartidos con otras configuraciones. Si había archivos preexistentes con estos nombres, restaurar su respaldo independiente en lugar de utilizar este proyecto como propietario.

## AAP

Crear una plantilla con credencial de máquina y escalamiento a `root`, inventario DEV, revisión SCM fija y formulario para identificador y ambiente. Mantener `autorizar_cambios: false` como valor inicial y utilizar una aprobación de workflow para la ejecución que lo cambia. Separar QA en otra plantilla/inventario. No habilitar preguntas de ejecución que permitan sustituir el inventario accidentalmente.

## Referencias

- [Ansible: hechos locales y directorio facts.d](https://docs.ansible.com/ansible/latest/playbook_guide/playbooks_vars_facts.html#adding-custom-facts).
- [Ansible: copy y atributos de archivo](https://docs.ansible.com/ansible/latest/collections/ansible/builtin/copy_module.html).
