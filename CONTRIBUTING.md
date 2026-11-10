# Trabajar en Telecom

Usar una rama por cambio y una pull request para revisarlo antes de incorporarlo. Describir el problema resuelto y las comprobaciones realizadas. No atribuir aportes a otra persona ni completar retrospectivamente seguimiento de clases.

Mantener Python 3.13 y las dependencias fijadas. Para la interfaz, usar `npm ci` y conservar `package-lock.json`; actualizar versiones solo como un cambio deliberado. Las comprobaciones básicas están en README y GitHub Actions. Las pruebas integradas requieren el entorno local y siempre destinos aislados.

Los archivos de `referencias/escritorio_original/codigo/` son una referencia histórica con SHA256: no formatearlos ni modificarlos. Los cambios del escritorio activo se hacen en `app/`. Las interfaces usan bases separadas.

No versionar credenciales, tokens, claves, respaldos operativos, perfiles Windows ni datos de motores. Los resultados nuevos de pruebas se guardan localmente; revisar su contenido antes de agregar expresamente evidencia pública. Una contraseña personal se configura en Telecom, no en el chat ni en un commit.

Conservar los registros de prueba y declarar límites reales. Un resultado local no acredita GitHub Actions, otro equipo ni una prueba auditiva que no se haya realizado.
