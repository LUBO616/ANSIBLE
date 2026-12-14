# Arquitectura del laboratorio

## Objetivo

Practicar automatización con destinos separados de desarrollo y calidad, conservar evidencia de cada operación y permitir recuperación antes de repetir el escenario. Proxmox VE aloja los servicios permanentes y las máquinas de prueba. AAP ejecuta los playbooks; Git conserva el código y Vault administra secretos.

## Máquinas y responsabilidades

| VMID | Función | vCPU | RAM | Disco virtual | Estado documentado |
|---|---|---:|---:|---:|---|
| 100 | Concert | 16 | 32 GiB | 300 GiB | Arranque y exportación de workflows completados |
| 101 | Vault Community | 4 | 8 GiB | 80 GiB | Instalación nueva, TLS y acceso disponibles |
| 102 | Ansible Automation Platform | 8 | 32 GiB | 150 GiB | Instalador finalizado; acceso y pruebas ad hoc completados |
| 103 | Grafana | Por definir | Por definir | Por definir | Identificador reservado |
| 110 | DEV P003 | 2 | 4 GiB | 30 GiB | Rocky Linux 10.2, SSH y snapshot previo |
| 111 | QA P003 | 2 | 4 GiB | 30 GiB | Rocky Linux 10.2, SSH y snapshot previo |

Las versiones son la línea base registrada en diciembre de 2026, no requisitos universales de compatibilidad. Los recursos virtuales no representan capacidad reservada en exclusiva. La suma de vCPU supera los hilos físicos disponibles; las pruebas se programan según consumo real.

## Relaciones

```mermaid
flowchart TD
    G[Git: código revisado] --> A[AAP: ejecución y aprobación]
    V[Vault: secretos] --> A
    C[Concert: coordinación] -. integración P019 .-> A
    A --> D[DEV: validación inicial]
    D --> R[Aprobación con evidencia]
    R --> Q[QA: mismo lote]
    Q -. métricas P013 .-> O[Grafana y Prometheus]
    P[Proxmox: recuperación] --> D
    P --> Q
```

Las líneas discontinuas identifican integraciones por validar. El estado de la plataforma no acredita que todos los proyectos del portafolio hayan sido ejecutados.

## Red e identidad

Los ejemplos públicos utilizan `192.0.2.0/24` y nombres de laboratorio. Las direcciones reales se guardan en inventarios privados o en AAP. Acceder a una UI por IP es compatible con mantener resolución de nombres interna para servicios; el certificado debe incluir la IP o el nombre utilizado en su SAN.

Separar el control de Proxmox, los servicios permanentes y los objetivos de parcheo. Una plantilla de P003 no debe recibir el hipervisor ni los servidores de AAP/Vault como destinos. Verificar la huella SSH fuera de banda y cargar credenciales distintas en DEV y QA.

## Almacenamiento

`concert-ssd` contiene Concert. `local-lvm` aloja Vault, AAP y DEV/QA. `vm-storage` es un thin pool externo recuperado y vacío tras la limpieza; no se considera un respaldo hasta almacenar y verificar una copia independiente. Ningún playbook del portafolio formatea pools ni elimina volúmenes huérfanos automáticamente.

## Capas de aprobación

El repositorio expresa las condiciones de entrada, pero los permisos de AAP y la revisión del cambio determinan quién puede autorizarlo. Un booleano `autorizar_cambios` evita ejecuciones accidentales; no reemplaza RBAC. La promoción requiere una revisión de código, el artefacto exacto y el resultado de DEV.

Fuente de la topología: [bitácora de infraestructura](../operacion/bitacora.md). Referencias de producto: [documentación oficial](../referencias.md).
