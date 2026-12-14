# P013 · Observabilidad Linux

Consultas PromQL, alertas y dashboard para contrastar disponibilidad, CPU, memoria y disco de DEV/QA antes y después de un cambio.

**Estado:** configuración implementada; Grafana, Prometheus y exporters deben desplegarse y validarse. No se presentan datos de demostración como métricas reales.

## Componentes

| Archivo | Función |
|---|---|
| configuracion/prometheus.example.yml | Scraping HTTPS con CA y etiqueta de ambiente |
| configuracion/node-exporter-web.example.yml | Listener TLS del exporter |
| configuracion/alertas.yml | Disponibilidad, memoria y espacio |
| grafana/dashboard.json | Cuatro paneles y selector DEV/QA |
| playbooks/validar.yml | Consulta sin cambios y rechazo de series ausentes |
| playbooks/crear-dashboard.yml | Creación protegida mediante API Grafana |

## Implementación

1. Disponer de Prometheus, Grafana y node_exporter. Configurar el exporter con --web.config.file y un certificado cuyo SAN cubra la IP/FQDN utilizado.
2. Copiar las configuraciones ajustadas fuera del repositorio. Verificar con promtool check config y promtool check rules antes de recargar Prometheus.
3. Restringir el acceso a 9100 al servidor de monitoreo. El ejemplo cifra el tráfico; para entornos compartidos añadir autenticación de cliente.
4. Crear en Grafana una fuente Prometheus con UID **prometheus-lab**, URL y CA correctas. Importar el JSON por UI o usar la API versionada del playbook.
5. Configurar un token de servicio Grafana con privilegio de creación en la carpeta autorizada, mediante GRAFANA_TOKEN en AAP. El playbook conserva cualquier dashboard existente.

```bash
ansible-playbook playbooks/validar.yml -e @/ruta/privada/observabilidad.yml
ansible-playbook playbooks/crear-dashboard.yml -e @/ruta/privada/observabilidad.yml -e '{"autorizar_cambios":true}'
```

La API utilizada es /apis/dashboard.grafana.app/v1, con el modelo JSON clásico en spec. Antes de ejecutar, comprobar su disponibilidad en la versión de Grafana instalada; si no está expuesta, importar el mismo JSON por la UI. No se reduce la validación TLS.

## Validación y límites

Comprobar al menos una serie válida por nodo y que las etiquetas ambiente diferencien DEV/QA. Simular pérdida de scraping en un exporter descartable para comprobar NodoSinMetricas. El estado up solo acredita una respuesta del exporter, no la salud de la aplicación ni de AAP.

Retener las ventanas de observación previas y posteriores en Prometheus. Las capturas de evidencia deben mostrar intervalo, instancia y cambio asociado. Un snapshot de Grafana no sustituye la conservación de series.

## Reversión

Restaurar la configuración previa de Prometheus, ejecutar promtool y recargar. El dashboard creado puede retirarse por UID después de confirmar que no se usa. Este proyecto no elimina fuentes de datos ni históricos.

## Referencias

- [Configuración Prometheus](https://prometheus.io/docs/prometheus/latest/configuration/configuration/).
- [Definición de reglas Prometheus](https://prometheus.io/docs/prometheus/latest/configuration/recording_rules/).
- [Dashboard HTTP API Grafana](https://grafana.com/docs/grafana/latest/developer-resources/api-reference/http-api/dashboard/).
