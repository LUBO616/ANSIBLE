# Inicio del repositorio

## 1. Revisar el contenido

Abrir `portafolio/index.html` en un navegador para recorrer la presentación. El portal utiliza archivos locales, sin CDN ni telemetría. Desde la raíz, consultar el [catálogo](../../proyectos/README.md) y elegir un proyecto según su dependencia y alcance.

## 2. Preparar un entorno de validación

Ejecutar en una estación de desarrollo Linux o WSL2, no en un host que se desea mantener sin actualizaciones:

```bash
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements-ci.txt
python herramientas/validar_repositorio.py
python herramientas/ejecutar_pruebas.py
python herramientas/comprobar_sintaxis.py
ansible-lint
```

Estas acciones instalan herramientas en el entorno virtual y verifican archivos locales; no despliegan proyectos. Python 3.12 y ansible-core 2.16.19 son la referencia de comprobación de esta entrega. Para otro Execution Environment, repetir las verificaciones y registrar su imagen por digest.

## 3. Preparar acceso

Crear una copia privada del [inventario](../../inventarios/README.md), sustituir direcciones de documentación y validar las huellas SSH. Usar un usuario administrativo de laboratorio con sudo controlado. No reutilizar la credencial del hipervisor para los nodos gestionados.

Los comandos de cada proyecto deben ejecutarse desde la raíz salvo indicación explícita. `-e @ruta/variables.yml` conserva tipos YAML: la cadena `"false"` no equivale al booleano `false` en una aprobación.

## 4. Ejecutar por alcance

Comenzar por P001, que consulta facts de Linux. P003 aplica un flujo propio de preparación, lote y aprobación. El resto de los proyectos se ejecuta individualmente conforme a su README. No existe un comando para desplegar los veinte proyectos sobre todos los hosts.

## 5. Conservar resultados

Guardar registros completos en un almacenamiento privado. Registrar commit, inventario, configuración, salida y validación funcional. Compartir en Git solo resúmenes sanitizados. El [informe de calidad](../calidad/validacion.md) describe los controles incluidos en el repositorio.
