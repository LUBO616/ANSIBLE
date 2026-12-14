# Referencias técnicas

Consulta de documentación primaria: 2026-12-14. Las versiones del laboratorio se registran por separado de las versiones de documentación upstream.

| Fuente | Uso en el proyecto |
|---|---|
| [DNF API: Base](https://dnf.readthedocs.io/en/latest/api_base.html) | Filtros de seguridad, resolución, descarga, firmas y transacción |
| [DNF API: Transaction](https://dnf.readthedocs.io/en/latest/api_transaction.html) | Conjuntos `install_set` y `remove_set` |
| [DNF API: Package](https://dnf.readthedocs.io/en/latest/api_package.html) | Campos NEVRA y origen de paquetes |
| [DNF Configuration Reference](https://dnf.readthedocs.io/en/latest/conf_ref.html) | GPG, dependencias débiles, installonly y políticas de resolución |
| [DNF Command Reference](https://dnf.readthedocs.io/en/latest/command_ref.html) | Consultas de paquetes y significado de filtros de seguridad |
| [Ansible: módulo reboot](https://docs.ansible.com/projects/ansible/latest/collections/ansible/builtin/reboot_module.html) | Recuperación de conexión tras reinicio |
| [AAP 2.7: nodos de aprobación](https://docs.redhat.com/en/documentation/red_hat_ansible_automation_platform/2.7/develop-ref_controller_approval_nodes) | Aprobación humana y caminos de rechazo/vencimiento |
| [AAP 2.7: workflows](https://docs.redhat.com/en/documentation/red_hat_ansible_automation_platform/2.7/develop-assembly_ug_controller_workflows) | Secuencia de plantillas, inventarios y permisos |
| [Proxmox: referencia oficial de qm](https://github.com/proxmox/pve-docs/blob/master/generated/qm.1-synopsis.adoc) | Snapshot, apagado y rollback de VM |

La política de baseline estricta, el esquema del manifiesto y las guardas de promoción son decisiones de diseño del proyecto. No se presentan como una certificación del fabricante ni como soporte oficial para una combinación concreta de versiones.
