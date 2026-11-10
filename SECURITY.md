# Seguridad del proyecto

Telecom es un prototipo académico de ejecución local. Los motores y la web se enlazan a loopback. La instalación en otro equipo requiere sus propias claves y cuentas. No se ha validado su exposición pública a Internet.

Mantener privado el repositorio mientras el equipo decide qué material divulgar. No incluir contraseñas en issues, comentarios, capturas o pull requests. Comunicar un problema al propietario del proyecto por un canal privado acordado; el equipo aún no ha definido una dirección pública de contacto.

Si se expone una credencial, revocarla o rotarla y revisar dónde se utilizó. Eliminar el archivo de la carpeta o agregarlo a `.gitignore` no lo retira del historial. Coordinar cualquier limpieza del historial con los colaboradores.

Las verificaciones previas a publicar detectan patrones conocidos y, opcionalmente, valores privados locales. No constituyen una certificación ni eliminan la necesidad de revisar el material que se comparte. Los respaldos operativos y sus claves permanecen fuera de Git, incluso si están cifrados.
