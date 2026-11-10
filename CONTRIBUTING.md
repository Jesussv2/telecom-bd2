# Trabajar en Telecom

Usar una rama por cambio y una pull request para revisarlo antes de incorporarlo. Describir el problema resuelto y las comprobaciones realizadas.

```powershell
git pull --ff-only
git switch -c mejora-descripcion
# Editar y comprobar los archivos elegidos.
git add ruta/del/archivo
git commit -m "Describir el cambio"
git push -u origin mejora-descripcion
```

Después, abrir la pull request en GitHub y pedir revisión al otro integrante. Si `git pull --ff-only` se detiene por cambios locales o divergencias, revisarlos en lugar de forzar o borrar archivos. No usar `git push --force` ni `--mirror`.

Para dar acceso a un integrante: en GitHub, *Settings → Collaborators → Add people*, invitar su **usuario de GitHub** y esperar a que acepte. Esa cuenta solo permite descargar el código; su cuenta de Telecom se crea aparte, desde **Usuarios y accesos**. No atribuir aportes a otra persona ni completar retrospectivamente seguimiento de clases.

Mantener Python 3.13 y las dependencias fijadas. Para la interfaz, usar `npm ci` y conservar `package-lock.json`; actualizar versiones solo como un cambio deliberado. Las comprobaciones básicas están en README y GitHub Actions. Las pruebas integradas requieren el entorno local y siempre destinos aislados.

Las reglas de negocio compartidas están en `app/`; la API (`web_api/`) y las pruebas las reutilizan.

No versionar credenciales, tokens, claves, respaldos operativos, perfiles Windows ni datos de motores. Antes de subir, revisar con `python -m scripts.revisar_repositorio --history`. Si aparece un secreto ya subido, detenerse y avisar: agregarlo a `.gitignore` después no lo borra del historial. Los resultados nuevos de pruebas se guardan localmente; revisar su contenido antes de agregar expresamente evidencia pública. Una contraseña personal se configura en Telecom, no en el chat ni en un commit.

Conservar los registros de prueba y declarar límites reales. Un resultado local no acredita GitHub Actions, otro equipo ni una prueba auditiva que no se haya realizado.
