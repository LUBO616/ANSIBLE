# Bitácora de infraestructura

**Corte:** 14 de diciembre de 2026. **Zona de operación:** America/Mexico_City.

Registro de la preparación del laboratorio. Los resultados de esta tabla proceden de salidas de consola y comprobaciones operativas de la infraestructura. No sustituyen las pruebas de los playbooks publicados en esta versión.

| Componente | Evidencia registrada | Alcance |
|---|---|---|
| Almacenamiento externo | Thin pool reactivado en `rw`; sin discos de VMs tras la limpieza | Disponibilidad lógica recuperada; salud física pendiente de diagnóstico específico |
| Concert, VM 100 | Nodo K3s Ready, pods de workflows Running, respuesta HTTPS y exportación de workflows | Recuperación de acceso y extracción; integración nueva pendiente |
| Vault, VM 101 | Instalación Community, Raft, TLS y acceso a UI | Servidor de laboratorio; HA multinodo no implementada |
| AAP, VM 102 | Instalador con `failed=0`, acceso a plataforma y ejecución ad hoc | Plataforma operativa; no equivale a todos los proyectos validados |
| DEV y QA | SSH por clave, Python 3.12.13 y elevación sudo comprobados | Conectividad y privilegio para el laboratorio |
| DEV y QA | Snapshot frío `p003-base-20261214`, sin memoria | Línea base anterior al parcheo |
| P003 | Nodos preparados sin actualizar paquetes | Aplicación y promoción de un lote pendientes |
| Grafana, VM 103 | ID reservado | Despliegue pendiente |

## Decisiones de diseño

Los servicios permanentes conservan los IDs 100–103. DEV y QA se mantienen como destinos independientes. Las direcciones y secretos operativos se excluyen del repositorio público. Las versiones registradas son RHEL 10.3 en AAP/Vault y Rocky Linux 10.2 en DEV/QA.

Los snapshots se tomaron con las VMs apagadas y luego se reiniciaron. Las advertencias de sobreaprovisionamiento se contrastaron con el uso físico del pool. No existe una prueba de restauración independiente documentada en esta versión; esa comprobación pertenece al cierre de P014 y a la preparación de los cambios con impacto.

## Siguiente evidencia necesaria

La aceptación de P003 requiere identificar revisión de Git y lote, registrar precheck, resultado de aplicación, decisión de reinicio, prueba funcional y aprobación de QA. Las integraciones con Vault, Grafana y Concert necesitan su propio registro de credenciales por referencia, endpoint verificado y resultado funcional. Las muestras sintéticas de tests no se registran como ejecuciones de plataforma.
