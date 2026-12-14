# P011 · Contenedores Podman

Despliegue reproducible de una aplicación HTTP de laboratorio mediante una unidad Quadlet rootless. El digest identifica el contenido de la imagen y evita que una etiqueta mutable cambie la aplicación entre ejecuciones.

**Estado:** implementación de referencia; ejecución y recuperación en el laboratorio pendientes.

## Alcance y requisitos

El usuario remoto dispone de Podman con Quadlet, cgroup v2 y una sesión systemd de usuario operativa. La imagen aprobada debe escuchar en un puerto no privilegiado y funcionar con raíz de solo lectura y un directorio /tmp escribible. No se instala ni actualiza Podman. El servicio se expone únicamente en 127.0.0.1; un proxy HTTPS y su autenticación pertenecen a una ampliación independiente.

La persistencia después de cerrar sesión requiere habilitar linger para el usuario desde una sesión administrativa. Esta decisión no se aplica automáticamente. Quadlet genera la unidad; la sección Install establece su arranque, sin ejecutar systemctl enable sobre una unidad transitoria.

## Preparación y ejecución

Desde esta carpeta:

1. Copiar inventario.example.yml y variables.example.yml a archivos privados fuera del repositorio.
2. Fijar imagen_referencia a una imagen verificada, con formato registro/ruta@sha256: seguido de 64 caracteres hexadecimales. No se entrega un digest ficticio.
3. Probar primero la imagen en una VM descartable y revisar sus requisitos de escritura.

```bash
ansible-playbook -i /ruta/privada/inventario.yml playbooks/desplegar.yml -e @/ruta/privada/variables.yml -e '{"autorizar_cambios":true}' --check --diff
ansible-playbook -i /ruta/privada/inventario.yml playbooks/desplegar.yml -e @/ruta/privada/variables.yml -e '{"autorizar_cambios":true}'
```

En AAP: plantilla con credencial Machine sin elevación, inventario limitado a la VM de aplicación y variables aprobadas. El runtime necesita ansible-core; no requiere colecciones adicionales.

## Validación

La ejecución debe completar la comprobación HTTP y una segunda ejecución no debe reescribir la unidad ni reiniciar un servicio activo. Revisar localmente systemctl --user status lab-web.service, podman inspect p011-lab-web y el digest de la imagen. El límite MemoryMax permite evaluar una carga acotada; no constituye dimensionamiento de producción.

## Reversión

El módulo template conserva una copia de la unidad anterior cuando cambia. Restaurar esa copia, recargar el gestor del usuario y volver a iniciar la unidad. Para contener un fallo:

```bash
ansible-playbook -i /ruta/privada/inventario.yml playbooks/detener.yml -e '{"autorizar_cambios":true}'
```

Detenerla no deshabilita su arranque futuro: retirar o restaurar el archivo Quadlet de este proyecto y recargar systemd si se decide desinstalarla. No borrar imágenes compartidas. Una actualización que altere datos externos requiere un plan propio de reversión.

## Referencia

[Podman: unidades Quadlet, rutas de usuario y arranque](https://docs.podman.io/en/stable/markdown/podman-systemd.unit.5.html).
