# P005 · Despliegue de aplicación web con liberaciones

**Estado:** implementación de referencia; pruebas de despliegue y retorno en laboratorio pendientes.

## Objetivo

Demostrar una liberación verificable con un directorio por versión, un enlace `current`, una unidad systemd dedicada y una prueba HTTP. El contenido se conserva bajo `/srv/ansible-lab-web/releases/`. Si falla el postcheck, el playbook recupera el enlace anterior y reinicia el servicio. En la primera liberación fallida, detiene el servicio y retira el enlace.

La aplicación es una página estática servida por `python3 -m http.server`, adecuada para el ejercicio. El servidor de Python no representa una arquitectura de publicación productiva. Un despliegue real requiere un servidor o contenedor apropiado, TLS, autenticación y controles de exposición.

## Arquitectura

```mermaid
flowchart TD
  A[Revisión Git fija] --> B[Versión inmutable]
  B --> C[Enlace current]
  C --> D[Servicio systemd]
  D --> E{HTTP y marcador válidos}
  E -->|Sí| F[Liberación aceptada]
  E -->|No| G[Recuperar enlace anterior]
```

## Requisitos y variables

Linux con systemd, `/usr/bin/python3`, SSH y `sudo`. No se instalan paquetes. Se reservan `/srv/ansible-lab-web` y la unidad `ansible-lab-web.service` para el proyecto. Si la unidad existente tiene otro contenido, el playbook aborta.

| Variable | Valor inicial | Función |
| --- | --- | --- |
| `autorizar_cambios` | `false` | Autorización booleana de despliegue o reversión. |
| `p005_release` | `v1.0.0` | Identificador inmutable del contenido. |
| `p005_bind` | `127.0.0.1` | Interfaz del servidor. |
| `p005_puerto` | `8088` | Puerto no privilegiado. |
| `p005_exponer_red` | `false` | Autorización adicional si el bind es `0.0.0.0`. |

La red queda local al nodo por defecto. Para observar la página desde el equipo de administración se puede usar un túnel SSH al puerto configurado. El proyecto no agrega reglas al firewall. SELinux se mantiene en su estado original.

## Aplicación y validación

```bash
ansible-playbook -i /ruta/privada/inventario.yml playbooks/desplegar.yml --limit web_dev -e @/ruta/privada/p005.yml -e '{"autorizar_cambios": true}' --check --diff
ansible-playbook -i /ruta/privada/inventario.yml playbooks/desplegar.yml --limit web_dev -e @/ruta/privada/p005.yml -e '{"autorizar_cambios": true}'
```

El postcheck exige HTTP 200 y un marcador que contiene la versión solicitada. El SHA256 del contenido queda como artefacto del trabajo. El modo `--check` omite el inicio del servicio y el postcheck, por lo que solo anticipa los cambios de archivos.

Para una segunda versión, cambiar `p005_release`. Una versión ya existente con otro SHA256 se rechaza. En la repetición de una versión idéntica, no se cambia el enlace ni se reinicia el servicio innecesariamente. Un cambio de puerto o bind se trata como modificación de infraestructura independiente y no se mezcla con la liberación de contenido.

## Reversión deliberada

```bash
ansible-playbook -i /ruta/privada/inventario.yml playbooks/revertir.yml --limit web_dev -e @/ruta/privada/p005.yml -e '{"autorizar_cambios": true, "p005_version_reversion": "v1.0.0"}'
```

Se valida que la versión anterior exista antes de modificar el enlace. El trabajo comprueba el marcador de retorno. El contenido de liberaciones anteriores no se elimina automáticamente: la retención se aplica después de una ventana de aceptación.

## AAP y aceptación

Crear plantillas separadas de desplegar y revertir, con inventario DEV, credencial sudo y revisión SCM fija. Tras probar una liberación y su retorno en DEV, promover la misma revisión y versión a QA. Criterios: servicio activo, respuesta 200, versión correcta, SHA256 registrado y retorno a la liberación anterior comprobado. Conservar el identificador del trabajo y los tiempos medidos; no presentar el funcionamiento del playbook como evidencia de haber ejecutado el laboratorio.

## Referencias

- [Python: limitaciones de http.server](https://docs.python.org/3/library/http.server.html).
- [Ansible: gestión de systemd](https://docs.ansible.com/ansible/latest/collections/ansible/builtin/systemd_service_module.html).
- [Ansible: manejo de errores con block y rescue](https://docs.ansible.com/ansible/latest/playbook_guide/playbooks_blocks.html).
