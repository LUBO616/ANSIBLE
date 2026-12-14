# Integración en GitHub y presentación

## Conservar el historial

La entrega puede incorporarse a una rama del repositorio existente. Esta operación permite comparar y aceptar los cambios antes de actualizar `main`. No requiere eliminar el repositorio ni forzar un push.

En una estación con acceso autorizado:

```bash
git clone https://github.com/LUBO616/ANSIBLE.git ANSIBLE-trabajo
cd ANSIBLE-trabajo
git status --short
git switch -c feat/portafolio-2026-12
```

Extraer el paquete en otro directorio. Copiar su contenido —incluidos los archivos de configuración— sobre `ANSIBLE-trabajo`, conservando `.git`. Revisar los archivos anteriores que sigan presentes: la copia no decide cuáles deben eliminarse. Si una ruta existente tiene contenido útil, integrarlo o moverlo de forma explícita antes de eliminarlo.

```bash
git diff --stat
git status --short
python herramientas/validar_repositorio.py
python herramientas/ejecutar_pruebas.py
python herramientas/comprobar_sintaxis.py
ansible-lint
```

Revisar archivos nuevos además del diff de archivos ya rastreados. Confirmar que no hay inventarios privados, lotes RPM, material criptográfico ni salidas operativas.

```bash
git add .
git diff --cached --stat
git diff --cached
git commit -m "feat: incorporar portafolio de automatizacion y P003"
git push -u origin feat/portafolio-2026-12
```

Abrir un Pull Request desde la rama y revisar la comprobación de CI. Integrar la rama después de la revisión. En AAP, actualizar el proyecto SCM a la revisión aceptada y volver a seleccionar las rutas de playbooks que hayan cambiado.

## Portal y portada

El README utiliza una animación GIF local y tiene una alternativa estática. El portal `portafolio/index.html` incluye búsqueda, filtros, fichas de proyecto y controles de movimiento. Abrirlo directamente o servirlo en localhost:

```bash
python3 -m http.server 8080 --bind 127.0.0.1
```

Navegar a `http://127.0.0.1:8080/portafolio/`. El servidor de vista previa solo escucha en la interfaz local.

## GitHub Pages opcional

El workflow `publicar-portafolio.yml` se ejecuta manualmente. Habilitar Pages con origen GitHub Actions y revisar su environment `github-pages`. Al ejecutarlo se publica únicamente el sitio preparado, sin inventarios privados ni resultados de jobs. La disponibilidad de Pages depende de la visibilidad del repositorio y del plan de GitHub.

El portal generado incorpora vistas de documentación y código para consultarlo sin un servidor de Markdown. Para reconstruirlo tras cambios:

```bash
python -m pip install -r requirements-web.txt
python herramientas/construir_portafolio.py
```

La publicación es una acción distinta de la validación de código. Referencias: [README y rutas relativas](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/customizing-your-repository/about-readmes), [GitHub Pages](https://docs.github.com/en/pages).
