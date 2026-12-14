# Fuentes técnicas

Referencias de consulta para la edición 2026.12. Las versiones registradas en el laboratorio se documentan por separado; consultar la matriz de soporte vigente antes de actualizar productos.

| Tema | Fuente primaria | Aplicación |
|---|---|---|
| Ansible | [Documentación de ansible-core](https://docs.ansible.com/ansible/latest/) | Inventarios, módulos, tipos y ejecución |
| Paquetes | [Módulo DNF](https://docs.ansible.com/ansible/latest/collections/ansible/builtin/dnf_module.html) | Semántica de filtros de seguridad y repositorios |
| Gestor RPM | [API de DNF](https://dnf.readthedocs.io/en/latest/api.html) | Resolución de transacciones en P003 |
| Plataforma | [AAP 2.7](https://docs.redhat.com/en/documentation/red_hat_ansible_automation_platform/2.7) | Instalación, credenciales, workflows y API |
| Proxmox | [Guía de administración](https://pve.proxmox.com/pve-docs/pve-admin-guide.html) | Almacenamiento, snapshots y backups |
| LVM | [lvmthin(7)](https://man7.org/linux/man-pages/man7/lvmthin.7.html) | Capacidad de pools y monitorización |
| Secretos | [Vault API](https://developer.hashicorp.com/vault/api-docs) | KVv2, AppRole y PKI |
| Contenedores | [Podman](https://docs.podman.io/en/latest/) | Red rootless y servicios Quadlet |
| Cumplimiento | [OpenSCAP](https://www.open-scap.org/tools/openscap-base/) | Evaluación y resultados de políticas |
| Métricas | [Prometheus](https://prometheus.io/docs/introduction/overview/) | Recopilación y reglas |
| Visualización | [Grafana](https://grafana.com/docs/grafana/latest/) | Datasources y dashboards |
| Orquestación | [IBM Concert](https://www.ibm.com/docs/en/concert) | Coordinación de workflows |
| GitHub | [Sintaxis de workflows](https://docs.github.com/en/actions/reference/workflows-and-actions/workflow-syntax) | CI, permisos y disparadores |
| Documentación | [README en GitHub](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/customizing-your-repository/about-readmes) | Navegación e imágenes relativas |

Cada proyecto enlaza las secciones específicas que sustentan su implementación. Los resultados de tests locales se acompañan de los comandos y el entorno utilizado en el [registro de validación](calidad/validacion.md).
