# Inventarios

Los archivos de `ejemplo/` utilizan direcciones reservadas para documentación. Se adaptan en una copia privada, excluida de Git. Las IP y credenciales del laboratorio se administran en AAP o en `inventarios/privado/`.

```bash
mkdir -p inventarios/privado
cp inventarios/ejemplo/hosts.yml inventarios/privado/hosts.yml
chmod 700 inventarios/privado
chmod 600 inventarios/privado/hosts.yml
ansible-inventory -i inventarios/privado/hosts.yml --graph
```

Editar direcciones antes de conectar. Los grupos `dev` y `qa` permiten limitar ejecución; los proyectos pueden requerir sus propios inventarios. P003 mantiene separación explícita de ambientes y una línea base comparable para promover un lote.

En AAP, crear dos inventarios independientes y asignar credenciales Machine distintas por ambiente. El directorio personal y el agente SSH del host AAP no se comparten automáticamente con el Execution Environment. Registrar las huellas SSH por un canal confiable antes de habilitar tareas. Mantener `host_key_checking` activo.

Referencia: [inventarios de Ansible](https://docs.ansible.com/ansible/latest/inventory_guide/intro_inventory.html).
