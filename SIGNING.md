# Firma de Instant

## Claves locales en Windows

Extrae el ZIP completo o actualiza el repositorio. Abre **Instant.cmd** con doble clic. El asistente comprueba Python 3.9 o posterior y Java 17 o posterior con keytool. Si falta alguno, ofrece instalarlo con WinGet. Sin WinGet, instala manualmente Python y un JDK y vuelve a abrir el asistente.

La primera vez, introduce dos veces una contraseña de al menos 20 caracteres ASCII imprimibles sin espacios en los extremos. Para una clave ya creada, introduce su contraseña. El asistente abre la carpeta privada `%USERPROFILE%\.instant-signing` y termina. Esta opción no inicia sesión en GitHub ni envía claves.

| Archivo | Qué guardar |
| --- | --- |
| Instant.p12 | Clave privada cifrada y certificado. Mantenlo en privado. |
| Instant.pem | Certificado público X.509 |
| Instant-public.pem | Clave pública |
| certificate.sha256 | Huella SHA-256 del certificado |

Copia la carpeta en un soporte privado y conserva la contraseña por separado. El asistente no guarda la contraseña en disco. Si cambias de ordenador, restaura esa carpeta antes de ejecutar el asistente. Si perdiste una clave anterior, crear otra no recupera la capacidad de firmar actualizaciones con la primera.

Solo se gestiona la clave de firma de Instant. El certificado es autofirmado, con RSA de 3072 bits y una vigencia de 40 años. El nombre del titular está configurado para el propietario de este repositorio.

## Primera publicación opcional

Abre **Publicar.cmd**. También comprueba GitHub CLI e inicia la autenticación por navegador si falta. Permite generar la clave durante el mismo proceso o usar la existente. Si la versión ya está publicada, termina sin modificar los secretos.

Antes de confirmar, guarda tu copia privada. Al escribir `PUBLICAR`, el asistente añade el certificado público a `signing/Instant.pem` en main, guarda el PKCS12 y su contraseña como dos secretos de GitHub Actions y lanza el workflow de publicación. Espera al resultado y abre el release cuando comprueba que incluye Instant.apk. Si se interrumpe, comprueba [Actions](https://github.com/Sergi-Lopez-Ruiz/Instant/actions/workflows/release.yml) antes de repetir.

Desde la terminal, `py -3 scripts/signing.py` hace solo la operación local. Para publicar, usa `py -3 scripts/signing.py --publish`. Para comprobar las tres dependencias sin instalar ni generar nada, usa `.\Instant.cmd --check`.

## Modelo de confianza

Quien pueda modificar y ejecutar workflows con acceso a los secretos podría usar la clave. Limita los permisos de escritura, revisa los cambios en .github/workflows y protege la cuenta. Base64 solo codifica el archivo. GitHub CLI cifra los secretos antes de enviarlos. Actions obtiene acceso a ambos al firmar. Si esa delegación no es aceptable, no confirmes el alta.

## Publicaciones posteriores

Incrementa versionCode y versionName en build.gradle.kts. Comprueba la prueba de firma de main y ejecuta **Actions → Instant Release → Run workflow** sobre main. El trabajo de compilación no recibe la clave. El de firma valida el certificado contra el del commit y ejecuta apksigner. Solo el trabajo de publicación tiene permiso para escribir el release. Un push ordinario utiliza una firma temporal y no publica el APK.

La primera versión prevista es v0.1.1. El enlace estable solo funcionará tras publicar.

https://github.com/Sergi-Lopez-Ruiz/Instant/releases/latest/download/Instant.apk
