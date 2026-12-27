# Instant

Una foto con dos pulsaciones del botón lateral. Prototipo para Android 10 o superior con cámara trasera.

## Primera prueba

1. Con el teléfono desbloqueado, abre Instant y concede el permiso de cámara. **Al concederlo se hace la primera foto.** Cada apertura posterior también dispara.
2. En un Samsung compatible, busca **Botón lateral** en Ajustes y elige **Doble pulsación → Abrir aplicación → Instant**. Esto sustituye el acceso anterior.
3. Apunta y pulsa dos veces. Mantén el teléfono quieto hasta la vibración. Comprueba la foto en la galería, en `Pictures/Instant`.

La app muestra un aviso durante la captura, sin visor. Solo usa la cámara en primer plano. El teléfono puede pedir desbloqueo. No escucha los botones de volumen ni requiere accesibilidad. La actividad de inicio es pública, así que abrirla desde otra aplicación también puede provocar una foto. No concede acceso a las fotos a quien la abre.

## Versión estable y verificación

Busca **Instant.apk** en [Releases](https://github.com/Sergi-Lopez-Ruiz/Instant/releases). Hasta la primera publicación solo hay pruebas. El APK de depuración usa otro certificado y hay que desinstalarlo antes de instalar el estable.

Cada publicación incluye el certificado X.509 (`Instant.pem`), la clave pública (`Instant-public.pem`), la huella SHA-256 del certificado y `SHA256SUMS`. Verifica el APK con las herramientas del SDK de Android.

```sh
apksigner verify --verbose --print-certs Instant.apk
openssl x509 -in Instant.pem -noout -fingerprint -sha256
```

Compara la huella SHA-256 del firmante con la del certificado, ignorando separadores y mayúsculas. Confirma la huella inicial con el propietario por un canal independiente y consérvala. Un certificado autofirmado permite verificar continuidad de la clave. El nombre del certificado por sí solo no acredita una identidad civil.

**Para el propietario en Windows** · Doble clic en [Instant.cmd](Instant.cmd) para gestionar las claves locales o en [Publicar.cmd](Publicar.cmd) para publicar. [Instrucciones y copia de seguridad](SIGNING.md).

## Compilación de prueba

En [Actions](https://github.com/Sergi-Lopez-Ruiz/Instant/actions/workflows/android.yml), abre una ejecución de **Instant APK** y busca el artefacto **Instant-debug**. Extrae el APK del ZIP. Es una compilación de prueba. La firma de depuración puede cambiar entre ejecuciones y obligar a desinstalar la versión anterior.

En local, con JDK 17, Android SDK 35 y Gradle 8.11.1, ejecuta `gradle assembleDebug lintDebug` en la raíz. El APK queda en `build/outputs/apk/debug/`.

## Pruebas pendientes en dispositivo

- Comprobar permiso denegado, cámara ocupada, orientación vertical y horizontal y salida a mitad de captura.
- Verificar que cada apertura genera un solo JPEG legible, que la vibración llega tras el guardado y que se vuelve a la pantalla anterior.
- Comparar diez arranques en frío y diez en caliente con `adb logcat -s Instant:I`. Los tiempos `request_ms` y `saved_ms` se cuentan desde la creación de la actividad. No incluyen la detección del doble toque ni todo el arranque del proceso.
- Medir la nitidez y la exposición con poca luz. CameraX usa Camera2 y prioriza latencia. Todavía no hay resultados en hardware.

Sin permiso de Internet, sin servicios en segundo plano y sin claves de firma en el repositorio.

