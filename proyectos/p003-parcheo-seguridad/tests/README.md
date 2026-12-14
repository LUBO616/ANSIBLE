# Pruebas offline de P003

Las pruebas se ejecutan con la biblioteca estándar de Python. Generan archivos temporales con contenido explícitamente sintético: **no son paquetes RPM y no pueden instalarse**.

```bash
python3 -m unittest discover -s proyectos/p003-parcheo-seguridad/tests -p 'test_*.py' -v
```

Cubren integridad del manifiesto, hashes del archivo y de cada RPM, detección de rutas peligrosas, duplicados, firma fallida, autorización booleana, aprobación DEV para QA, cambio de línea base e idempotencia del resultado exacto.

Estas pruebas no sustituyen una ejecución de la API DNF4 en Rocky/RHEL, la verificación criptográfica de RPM reales ni una ventana de parcheo en AAP. Esos criterios se documentan en [Validación](../docs/validacion.md).
