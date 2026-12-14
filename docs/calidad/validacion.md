# Validación de la edición 2026.12

## Alcance de los controles

Los controles verifican archivos y comportamientos aislados. No se conectan al laboratorio ni aplican parches. La instalación de herramientas se limita a un entorno virtual de desarrollo.

| Control | Qué verifica | Qué requiere validación adicional |
|---|---|---|
| Estructura | Veinte proyectos, catálogo y README por proyecto | Valor funcional del escenario completo |
| YAML / JSON | Sintaxis, carga y claves YAML no duplicadas | Variables privadas y datos reales |
| Enlaces | Existencia de referencias relativas Markdown | Disponibilidad de endpoints externos |
| Python | Análisis de sintaxis y suites de pruebas | Servicios y librerías de destino |
| Ansible | `--syntax-check` y perfil `basic` de ansible-lint | Ejecución en EE y hosts reales |
| Portal | Navegación, búsqueda y adaptación de pantalla | Revisión final al publicarlo en Pages |
| Credenciales | Patrones de claves privadas y tokens literales comunes | Revisión manual de sensibilidad y permisos |

El control de patrones no es un escáner exhaustivo de secretos. Las revisiones automáticas complementan la revisión de cambios y no acreditan cumplimiento normativo.

## Reproducción

```bash
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements-ci.txt
python herramientas/validar_repositorio.py
python herramientas/ejecutar_pruebas.py
python herramientas/comprobar_sintaxis.py
ansible-lint
```

Las fixtures de pruebas son sintéticas. Los validadores y clientes se prueban contra esos datos o transportes simulados. La falta de credenciales reales forma parte del aislamiento de los tests.

## Criterios de laboratorio

Antes de declarar un proyecto validado: registrar revisión de Git, versiones del EE y servicios, inventario, inputs revisados, ejecución real y salida sanitizada. Comprobar el efecto funcional y probar recuperación en un destino de laboratorio independiente.

En P003, incluir el manifiesto y hash del lote aprobado, estado base de ambos ambientes, resultado de DEV, decisión de reinicio y aprobación para QA. La compatibilidad efectiva del adaptador DNF4 y de los RPM firmados se verifica en Rocky/RHEL con una transacción real autorizada.

## Registro local

Los resultados ejecutados para esta edición se documentan en [resultado-validacion.json](resultado-validacion.json). La validación de infraestructura anterior consta en la [bitácora](../operacion/bitacora.md).

### Resultado del 14 de diciembre de 2026

| Comprobación | Resultado |
|---|---|
| Catálogo y referencias Markdown | Veinte proyectos, sin referencias locales rotas |
| Sintaxis de Ansible | 32 de 32 playbooks correctos |
| Pruebas unitarias | 72 casos aprobados en ocho suites |
| Ansible Lint | Cero fallos de reglas; perfil requerido `basic` |
| Casos de ejecución aislada | Nueve escenarios de captura, deriva y rechazo de autorizaciones aprobados |
| Portal | Búsqueda, filtro por dominio, estado vacío y pausa comprobados |
| Pantalla móvil | 390 px, sin desbordamiento horizontal |
| Movimiento reducido | Preferencia del sistema respetada |

Entorno de comprobación: Python 3.12.16, ansible-core 2.16.19 y ansible-lint 24.12.2. La inspección del portal utilizó Chromium 133 en un entorno aislado. Las pruebas no alteraron la paquetería de DEV ni QA. Los controles del portal y los casos unitarios se realizaron con datos locales y simulados.
