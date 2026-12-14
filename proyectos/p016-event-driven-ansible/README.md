# P016 · Event-Driven Ansible

Demostración local de un evento firmado que activa un diagnóstico de solo lectura. La fuente verifica HMAC-SHA256, edad, esquema y servicio permitido; un registro SQLite impide procesar de nuevo un ID aceptado.

**Estado:** implementación de referencia y pruebas unitarias locales; ejecución del rulebook en el Decision Environment pendiente.

## Diseño

El productor genera un evento **simulado** de lab-web.service en DEV. La fuente no abre un puerto ni recibe solicitudes de Internet. El rulebook únicamente consulta el estado del servicio; no reinicia procesos ni aplica remediaciones.

Se acepta una antigüedad máxima de cinco minutos y un adelanto máximo de treinta segundos. La fuente admite como máximo cien eventos y un archivo de un MiB. La deduplicación evita repeticiones, pero no constituye entrega exactamente una vez: un fallo después de registrar el evento y antes de ejecutar el diagnóstico puede perder esa acción. En producción se requiere una cola persistente y confirmación de procesamiento.

## Ejecución local

Requiere ansible-rulebook, ansible-runner y sus dependencias de runtime instaladas en un entorno específico. El plugin utiliza solamente biblioteca estándar de Python; no depende de una colección adicional.

Desde esta carpeta, preparar un directorio privado y una clave temporal:

```bash
install -d -m 0700 /var/tmp/p016-demo
export EVENTOS_HMAC_KEY="$(python3 -c 'import secrets; print(secrets.token_hex(32))')"
python3 herramientas/generar_evento.py --salida /var/tmp/p016-demo/eventos.jsonl
ansible-rulebook --rulebook rulebooks/diagnostico.yml --inventory /ruta/privada/inventario.yml --source-dir fuentes --vars variables.example.yml
unset EVENTOS_HMAC_KEY
```

El comando de generación exige un archivo nuevo. Para repetir un caso, utilizar otro archivo y ajustar archivo_eventos; conservar el estado para probar la deduplicación.

## AAP y evolución

En una activación administrada, empaquetar el plugin en una colección/Decision Environment aprobado, inyectar la clave como credencial y proveer almacenamiento persistente al registro. Los archivos de este ejemplo local no aparecen automáticamente en un contenedor de EDA. La promoción a una acción de cambio requiere una plantilla acotada, aprobación y límites de concurrencia; no basta con cambiar el nombre del playbook.

## Validación y reversión

Ejecutar python3 -m unittest discover -s tests -v. Comprobar aceptación de firma válida, rechazo de alteraciones/expiración y persistencia del ID tras reabrir la base. En el runtime EDA, repetir el mismo evento y confirmar que no dispara una segunda consulta. Detener la activación revierte el procesamiento; no hay cambios de sistema que deshacer.

## Referencias

- [Fuentes y plugins de ansible-rulebook](https://docs.ansible.com/projects/rulebook/en/latest/sources.html).
- [Acciones run_playbook y variables](https://docs.ansible.com/projects/rulebook/en/latest/actions.html).
