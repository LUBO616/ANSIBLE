# Diagnóstico de AAP y servicios del laboratorio

## Gateway: nombre resuelto en el host, fallo dentro del contenedor

Un timeout durante el registro de servicios no demuestra un fallo de la base de datos. Comparar resolución y conectividad desde el host y desde los contenedores afectados. `myhostname` puede resolver el nombre local en el host mientras la ruta DNS usada por otro proceso falla.

```bash
hostname -f
getent ahostsv4 aap01.ansible.test
podman exec automation-gateway getent ahostsv4 aap01.ansible.test
podman exec automation-gateway-proxy getent ahostsv4 aap01.ansible.test
systemctl --user status automation-gateway automation-gateway-proxy --no-pager
podman logs --tail 100 automation-gateway-proxy
```

En el laboratorio se estabilizó la resolución mediante una entrada local coherente con la IP del servidor. El nombre interno puede seguir siendo necesario aunque la UI se consulte por IP. Corregir la fuente de resolución utilizada por los contenedores y verificar respuesta HTTPS con una CA confiable antes de repetir la fase del instalador.

Evitar reiniciar servicios mientras el instalador los modifica. Una repetición del instalador debe usar el inventario y las credenciales originales; no crear contraseñas nuevas para resolver un timeout. Revisar logs antes de compartirlos.

## Ejecución de jobs: selección de red rootless

La configuración heredada de `DEFAULT_CONTAINER_RUN_OPTIONS` en el laboratorio incluía `slirp4netns:enable_ipv6=true`. El host registró Podman 6.1.4 y disponibilidad de `pasta`. Se cambió la opción por `pasta` mediante la variable persistente del inventario del instalador y se repitieron las pruebas ad hoc.

```yaml
controller_extra_settings:
  - setting: DEFAULT_CONTAINER_RUN_OPTIONS
    value:
      - --network
      - pasta
      - --security-opt
      - label=level:s0:c100,c200
```

Este es un ajuste de la combinación observada, no una instrucción universal para todas las versiones de AAP o Podman. Antes de aplicarlo, comprobar los valores existentes y las recomendaciones del fabricante. No sobrescribir otras opciones de seguridad o conectividad sin revisarlas.

## SSH: clave aceptada en terminal, fallo en AAP

Comprobar el contenido completo de la clave privada, formato OpenSSH, salto de línea final, passphrase y credencial seleccionada. La carga en `ssh-agent` del usuario del host no garantiza que un job use esa identidad. Los errores de `libcrypto`, autenticación y host key corresponden a causas distintas; resolverlos por separado.

Para validar conectividad, utilizar un job con `ansible.builtin.ping`. Para comprobar privilegio, usar `id -u` con `become` y registrar cero como UID esperado. Un módulo `command` puede marcar `changed` aunque consulte información; declarar `changed_when: false` en tareas de lectura.

## Concert: k3s activo, comando no encontrado

El servicio puede estar activo aunque `sudo` no incluya `/usr/local/bin` en su PATH. La instalación registrada respondió al binario absoluto:

```bash
sudo /usr/local/bin/k3s kubectl get nodes
sudo /usr/local/bin/k3s kubectl get pods -n concert-workflows
```

Un HTTP 303 confirma una redirección; no prueba el flujo completo de autenticación. Inspeccionar destino, puertos, SAN del certificado y funcionalidad desde la UI. Una lista de direcciones link-local para el hostname requiere revisar resolución antes de asumir que el servicio cayó.

Referencias: [red Podman](https://docs.podman.io/en/latest/markdown/podman-network.1.html), [documentación de AAP](https://docs.redhat.com/en/documentation/red_hat_ansible_automation_platform/2.7), [CLI K3s](https://docs.k3s.io/cli).
