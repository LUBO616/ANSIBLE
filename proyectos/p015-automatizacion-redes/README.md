# P015 · Automatización de redes

Inspección de conectividad lógica Linux y de un endpoint de estado HTTPS. Produce evidencias sobre interfaces, rutas y listeners sin alterar rutas, DNS, firewall ni equipos de red.

**Estado:** implementación de referencia; ejecución contra los activos del laboratorio pendiente.

## Entradas y alcance

- Una credencial SSH de lectura y un inventario limitado a hosts Linux con iproute2.
- Un endpoint GET de salud documentado por el propietario del servicio.
- CA confiable en el EE. RED_API_TOKEN solo si la API requiere Bearer, inyectado como credencial.

El ejemplo /api/health es un contrato de muestra que debe sustituirse por una ruta real del producto; no se afirma que exista en cualquier dispositivo. No se ejecutan comandos CLI de fabricantes ni se modifica un switch o firewall.

## Uso

```bash
ansible-playbook -i /ruta/privada/inventario.yml playbooks/inspeccionar-linux.yml
ansible-playbook playbooks/consultar-api.yml -e @/ruta/privada/red.yml
```

En AAP, crear una plantilla para cada playbook. La inspección Linux usa Machine sin become. La consulta API ejecuta en el EE y requiere salida HTTPS hacia el destino, no conectividad desde el navegador del operador.

## Validación

Revisar la interfaz esperada, dirección, gateway y puertos de aplicación. HTTP 200 o 204 solo valida el contrato definido; no garantiza una transacción de negocio. Comparar las evidencias previas/posteriores de P003. El cuerpo de la API y el token no se imprimen.

## Recuperación y límites

Los playbooks son de consulta y no requieren rollback. El rechazo de un certificado, una redirección o un código inesperado detiene la comprobación para investigar el origen. No se usa curl -k ni se relaja la comprobación de host SSH.

Los resultados pueden contener direcciones internas. Se conservan como artifacts privados de AAP; para un portafolio público se utiliza una muestra anonimizada.

## Referencias

- [Ansible command: ejecución y argv](https://docs.ansible.com/projects/ansible/latest/collections/ansible/builtin/command_module.html).
- [Ansible URI: TLS y códigos esperados](https://docs.ansible.com/projects/ansible/latest/collections/ansible/builtin/uri_module.html).
