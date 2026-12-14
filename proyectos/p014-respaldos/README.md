# P014 · Respaldos verificables

Herramienta de respaldo de archivos regulares con manifiesto SHA256, validación del contenedor y recuperación en un directorio nuevo. Permite practicar integridad y restauración sin escribir sobre el sistema original.

**Estado:** implementación de referencia; pruebas con archivos sintéticos. Falta ejecutar una restauración supervisada de datos del laboratorio.

## Alcance

Admite archivos regulares hasta 64 GiB por copia y 100 000 archivos. Rechaza enlaces simbólicos, sistemas virtuales, directorios raíz y destinos incluidos en el origen. Conserva el contenido; no es un respaldo de bloques, bases de datos, ACL, atributos extendidos ni etiquetas SELinux. La recuperación produce archivos 0600 para inspección, sin restablecer propietarios ni bits privilegiados.

Las aplicaciones deben estar detenidas o utilizar su mecanismo de copia consistente. Un archivo que cambie durante la lectura provoca fallo. Ni un tar de una base activa ni un snapshot en el mismo disco constituyen una estrategia completa de recuperación.

## Uso local

```bash
python3 herramientas/respaldo.py plan --origen /opt/laboratorio/datos --destino /mnt/backups/p014
python3 herramientas/respaldo.py crear --origen /opt/laboratorio/datos --destino /mnt/backups/p014 --autorizar-cambios
python3 herramientas/respaldo.py verificar --archivo /mnt/backups/p014/copia.tar.gz
python3 herramientas/respaldo.py recuperar --archivo /mnt/backups/p014/copia.tar.gz --destino /mnt/recuperacion/nueva --autorizar-cambios
python3 herramientas/respaldo.py retencion --destino /mnt/backups/p014 --dias 30
```

Sustituir copia.tar.gz por el nombre devuelto. El directorio padre de recuperación debe existir; el destino final no debe existir. Conservar juntos tar.gz y su archivo .sha256. El manifiesto detecta corrupción accidental; para autenticidad frente a un atacante, firmar y guardar las sumas en un repositorio separado protegido.

## AAP

La plantilla playbooks/respaldar.yml usa una credencial Machine con acceso de lectura a los orígenes y escritura en el destino. El valor inicial operacion_respaldo=plan no crea una copia. Para crearla se requieren operacion_respaldo=crear y autorizar_cambios=true como booleano.

```bash
ansible-playbook -i /ruta/privada/inventario.yml playbooks/respaldar.yml -e @/ruta/privada/respaldos.yml
python3 -m unittest discover -s tests -v
```

## Criterio de aceptación y retención

Una copia se acepta al verificar la suma global y cada archivo, recuperar en espacio aislado y comparar el contenido relevante. Registrar duración, tamaño y tiempo de recuperación. Mantener una copia fuera del disco o hipervisor de origen; un directorio local es solo preparación.

La operación retencion **solo informa** copias antiguas. No borra archivos. La política de conservación y el cifrado del destino dependen de la clasificación de datos; las copias nunca deben publicarse en Git.

## Reversión

La creación no modifica el origen. Una recuperación se realiza en una ruta nueva y no sustituye servicios. Promover los archivos recuperados requiere revisión de propietarios, permisos, SELinux y consistencia de aplicación.

## Referencias

- [Python tarfile y seguridad de extracción](https://docs.python.org/3/library/tarfile.html).
- [Python hashlib](https://docs.python.org/3/library/hashlib.html).
- [Proxmox: backup y restauración](https://pve.proxmox.com/pve-docs/chapter-vzdump.html).
