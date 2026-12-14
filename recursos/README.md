# Identidad visual

El sistema visual utiliza negro, rojo y tipografía técnica. Las formas geométricas representan conexiones y control del cambio; no son un panel de telemetría en tiempo real.

| Recurso | Uso |
|---|---|
| [Portada GIF](animaciones/portada.gif) | Cabecera animada de GitHub |
| [Portada PNG](imagenes/portada.png) | Lectura sin movimiento y documentos |
| [Arquitectura SVG](imagenes/arquitectura.svg) | Relación entre código, ejecución y promoción |

La animación dura seis segundos y se repite de forma continua. La alternativa estática está disponible desde el README. El portal implementa su propia animación con CSS, control de pausa y preferencia de movimiento reducido.

Para regenerar la portada, utilizar Python con Pillow y una fuente local compatible (DejaVu Sans o Arial):

```bash
python herramientas/generar_identidad.py
```

Para actualizar las vistas HTML después de editar la documentación:

```bash
python -m pip install -r requirements-web.txt
python herramientas/construir_portafolio.py
python herramientas/validar_portafolio.py
```

Los recursos visuales originales se distribuyen con la licencia del repositorio. Las marcas de productos mencionadas en la documentación conservan sus respectivos titulares.
