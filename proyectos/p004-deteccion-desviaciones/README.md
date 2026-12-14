# P004 · Detección de desviaciones

**Estado:** implementación de referencia; validación de laboratorio pendiente.

## Objetivo y alcance

Detectar cambios en archivos seleccionados comparando su SHA256, existencia, tipo, propietario, grupo, permisos y destino de enlaces simbólicos contra una referencia aprobada. No se guarda el contenido de esos archivos y no se intenta restaurarlo automáticamente.

La primera ejecución registra la referencia. Las siguientes comparan el estado actual. Una desviación hace fallar el trabajo después de guardar el informe, salvo que se active explícitamente el modo informativo. Una línea base representa una aprobación administrativa; no demuestra por sí misma que la configuración sea segura.

## Entradas y requisitos

Se requiere SSH, Python 3 y permiso de lectura de las rutas. `become` permite calcular sumas en archivos restringidos. Todos los módulos forman parte de Ansible Core.

| Variable | Función |
| --- | --- |
| `p004_rutas` | Lista exacta de archivos o enlaces que deben compararse. |
| `p004_directorio_base` | Carpeta privada y persistente del ejecutor con las referencias. |
| `p004_directorio_informes` | Carpeta privada para informes. |
| `autorizar_linea_base` | Autoriza crear una referencia, inicialmente `false`. |
| `p004_permitir_reemplazo_base` | Permite reemplazar una referencia anterior, inicialmente `false`. |
| `p004_fallar_con_desviaciones` | Falla ante diferencias; inicialmente `true`. |

Los ejemplos cubren `sshd_config`, `hosts` y `dnf.conf`. Para SSH con fragmentos `sshd_config.d`, agregar cada archivo relevante: el checksum del principal no detecta cambios en los incluidos. Los enlaces se evalúan como enlaces; el archivo de destino debe añadirse por separado si también necesita seguimiento.

## Ejecución

Desde esta carpeta y con rutas privadas ya definidas en `p004.yml`:

```bash
ansible-playbook -i /ruta/privada/inventario.yml playbooks/registrar-base.yml --limit nodo_dev -e @/ruta/privada/p004.yml -e '{"autorizar_linea_base": true}'
ansible-playbook -i /ruta/privada/inventario.yml playbooks/comparar.yml --limit nodo_dev -e @/ruta/privada/p004.yml
```

El segundo comando no modifica los archivos evaluados. Los cambios de estado corresponden a las evidencias escritas en el ejecutor. Una referencia inexistente, de otro activo o con otra lista de rutas detiene la comparación.

## Prueba de aceptación

1. Registrar la base de un archivo de prueba dentro de una VM desechable.
2. Comparar sin modificarlo: cero diferencias.
3. Modificar su contenido o sus permisos: el trabajo debe fallar y señalar la propiedad distinta en el JSON.
4. Eliminar el archivo: debe registrarse `existe: false`.
5. Restaurar manualmente el archivo de prueba y comprobar que desaparece la desviación.
6. Intentar registrar otra base sin aprobación de reemplazo: debe abortar.

No utilizar una modificación de `sshd_config` como primera prueba de deriva. Un archivo de laboratorio como `/var/tmp/p004-prueba.conf` permite ejercitar el flujo sin comprometer el acceso administrativo.

## AAP y custodia

Usar dos plantillas: **P004 · Registrar referencia**, con aprobación, y **P004 · Comparar**, programable. El almacenamiento local del Execution Environment no es persistente entre trabajos. Montar de forma controlada un volumen de evidencias o recuperar la referencia desde un repositorio de artefactos privado antes del trabajo. Para la plantilla de comparación, montar la línea base con permisos de solo lectura. No convertir las referencias internas en archivos públicos del repositorio.

## Reversión y limitaciones

La detección no requiere reversión del destino. Si una desviación es legítima, aprobar la nueva configuración y archivar la base anterior antes de sustituirla. Si no lo es, remediar mediante un proyecto propietario de esa configuración. El proyecto no vigila cambios en tiempo real y un administrador con privilegios sobre las referencias podría alterarlas; su custodia debe estar separada del nodo evaluado.

## Referencias

- [Ansible: stat y checksum_algorithm](https://docs.ansible.com/ansible/latest/collections/ansible/builtin/stat_module.html).
- [Ansible: operaciones sobre listas](https://docs.ansible.com/ansible/latest/playbook_guide/playbooks_filters.html#selecting-from-sets-or-lists-set-theory).
