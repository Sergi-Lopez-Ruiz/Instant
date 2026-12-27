# Firma de Instant

## Alta única en el ordenador del propietario

Requiere Python 3.9 o posterior, un JDK 17 o posterior con keytool en PATH y GitHub CLI. En Windows, desde PowerShell y con el repositorio descargado, ejecuta lo siguiente.

```powershell
gh auth login --hostname github.com
py -3 scripts/signing.py
```

Si ya has iniciado sesión en GitHub CLI con la cuenta propietaria, omite el primer comando. Revisa el código antes de introducir credenciales. La contraseña se pide en la terminal, sin eco. Guárdala en tu gestor de contraseñas.

El script crea un PKCS12 local cifrado en `~/.instant-signing/Instant.p12`. Usa RSA de 3072 bits y un certificado autofirmado de 40 años. Conserva una copia privada cifrada fuera del ordenador. Nunca publiques el archivo ni su contraseña. No reutilices esta clave para documentos ni para otros proyectos.

Al confirmar con `PUBLICAR`, el script añade solo el certificado a `signing/Instant.pem` en main. Envía el almacén y su contraseña por la entrada estándar de GitHub CLI a los secretos de Actions y solicita la publicación. Si se interrumpe, vuelve a ejecutarlo con el mismo archivo. Si ya hay certificado, el script exige que coincida.

## Modelo de confianza

Quien pueda modificar y ejecutar workflows con acceso a los secretos podría usar la clave. Limita los permisos de escritura, revisa los cambios en .github/workflows y protege la cuenta. Base64 solo codifica el archivo. GitHub CLI cifra los secretos antes de enviarlos. Actions obtiene acceso a ambos al firmar. Si esa delegación no es aceptable, no confirmes el alta.

## Publicaciones posteriores

Incrementa versionCode y versionName en build.gradle.kts. Comprueba la prueba de firma de main y ejecuta **Actions → Instant Release → Run workflow** sobre main. El trabajo de compilación no recibe la clave. El de firma valida el certificado contra el del commit y ejecuta apksigner. Solo el trabajo de publicación tiene permiso para escribir el release. Un push ordinario utiliza una firma temporal y no publica el APK.

La primera versión prevista es v0.1.1. El enlace estable solo funcionará tras publicar.

https://github.com/Sergi-Lopez-Ruiz/Instant/releases/latest/download/Instant.apk
