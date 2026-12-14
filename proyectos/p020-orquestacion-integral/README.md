# P020 · Orquestación integral

Promoción del mismo lote de parches de DEV a QA mediante evidencia verificable, aprobación y correlación entre AAP, Vault, observabilidad y Concert.

**Estado:** contrato de promoción y herramientas implementados; ensayo completo con los servicios del laboratorio pendiente.

## Flujo de trabajo

El archivo contrato/pipeline.yml documenta las etapas. Cada proyecto conserva una responsabilidad concreta:

| Componente | Responsabilidad |
|---|---|
| P003 / AAP | Construir y aplicar lote; reinicio autorizado; postcheck |
| P009 / Vault | Custodiar secretos y suministrar identidades de alcance limitado |
| P013 / Grafana + Prometheus | Revisar y conservar ventanas antes/después |
| P019 / Concert | Coordinar solicitud y correlacionar el resultado |
| P020 | Comprobar aprobación, evidencia DEV y destino QA |

La herramienta de promoción inicia únicamente la **aplicación en QA**. El reinicio y postcheck se ejecutan como etapas separadas de P003; esto permite mantener aprobación específica para un reinicio y detener la secuencia ante una validación funcional fallida.

## Preparación

1. Ejecutar P003 en DEV con commit fijado y lote identificado por SHA256.
2. Completar reinicio, cuando corresponda, y postcheck DEV con p003_exigir_kernel_actual=true.
3. Conservar los dos job IDs de aplicación y postcheck. Ambos deben usar el mismo cambio, commit, lote e inventario; el postcheck debe haber comenzado después de terminar la aplicación.
4. Revisar las métricas y documentar su referencia.
5. Completar contrato/aprobacion.example.json fuera del repositorio. Las fechas son Unix UTC; la vigencia máxima es ocho horas.
6. Preparar la solicitud QA de P017 con ese mismo lote y con aprobacion_dev igual al id_aprobacion.

La clave PROMOCION_HMAC_KEY debe ser un secreto hexadecimal de al menos 32 bytes, administrado por el aprobador y el verificador. Puede custodiarse en Vault. La cuenta que solicita el cambio no debe tener acceso a la clave de aprobación.

## Aprobación y promoción

Desde esta carpeta:

```bash
python3 herramientas/promocion.py firmar --entrada /ruta/privada/aprobacion.json --salida /ruta/privada/aprobacion-firmada.json --autorizar-promocion
python3 herramientas/promocion.py revisar --aprobacion /ruta/privada/aprobacion-firmada.json --config-qa /ruta/privada/qa.json --lote /ruta/privada/lote.tar.gz
python3 herramientas/promocion.py ejecutar --aprobacion /ruta/privada/aprobacion-firmada.json --config-qa /ruta/privada/qa.json --lote /ruta/privada/lote.tar.gz --autorizar-cambios --registro /ruta/privada/promociones.sqlite --esperar 1800
```

Firmar exige una decisión explícita. Revisar verifica firma, vigencia y SHA256 local, consulta en AAP los trabajos DEV y comprueba la configuración QA sin lanzar un trabajo. Ejecutar realiza las mismas comprobaciones y usa el cliente protegido de P017.

AAP_URL, AAP_TOKEN y AAP_CA_BUNDLE se suministran como en P017. Las credenciales no se incluyen en los archivos JSON.

## Autoridad de la aprobación

HMAC demuestra posesión de una clave compartida; el campo aprobador es una referencia, no una firma digital individual. Este mecanismo sirve para el laboratorio cuando la custodia de la clave está separada de quien solicita el cambio. En un entorno de equipo, preferir nodos de aprobación nativos de AAP con RBAC, auditoría y cuentas personales, o un servicio de firmas institucional.

La API debe acreditar un único host esperado con tareas procesadas, sin fallos ni errores ignorados, y el artifact final p003_evidencia de cada etapa. Ambas huellas RPM deben coincidir y el postcheck debe acreditar kernel_validado=true. Un successful vacío o con solo metadatos queda bloqueado.

Una aprobación en texto libre no autoriza QA. Tampoco basta con que el trabajo DEV haya finalizado: se valida el postcheck, el commit, el lote y su secuencia. La evidencia de observabilidad permanece sujeta a revisión del operador; la herramienta no interpreta capturas de Grafana ni declara salud funcional a partir de un código HTTP.

## Fallos y recuperación

Cualquier discrepancia bloquea el lanzamiento QA. El registro de P017 evita reenviar la misma solicitud desde el mismo registro. Si el POST pierde su respuesta, consultar AAP antes de un nuevo intento.

Después de un cambio, una reversión se decide por ambiente con el procedimiento P003 y su snapshot previo. No revertir DEV/QA de forma automática en paralelo. Conservar los job IDs, aprobación y hashes en el expediente privado del cambio.

## Validación

```bash
python3 -m unittest discover -s tests -v
```

Los casos sintéticos prueban firma alterada, expiración, lote distinto, destino distinto y fallo DEV. La aceptación del laboratorio requiere además verificar por API los trabajos reales, ensayar un rechazo QA y completar postcheck y observación posterior.

## Referencias

- [AAP: workflow y nodos de aprobación](https://docs.redhat.com/en/documentation/red_hat_ansible_automation_platform/2.7/develop-proc_controller_create_workflow_template).
- [HashiCorp Vault: AppRole](https://developer.hashicorp.com/vault/docs/auth/approle).
- [Python hmac](https://docs.python.org/3/library/hmac.html).
