"""One-time owner setup. Run locally, never in Actions."""
import base64
import getpass
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

REPO = "Sergi-Lopez-Ruiz/Instant"
API = f"repos/{REPO}"
CERT = "signing/Instant.pem"
STORE = Path.home() / ".instant-signing" / "Instant.p12"


def gh(*args, data=None):
    return subprocess.run(["gh", *args], input=data, stdout=subprocess.PIPE,
                          check=True).stdout.decode("utf-8").strip()


def certificate(path, password):
    def keytool(*args):
        return subprocess.run(
            ["keytool", *args, "-alias", "instant", "-keystore", str(path),
             "-storetype", "PKCS12", "-storepass:env", "INSTANT_PASS"],
            env=dict(os.environ, INSTANT_PASS=password), check=True,
            stdout=subprocess.PIPE, stdin=subprocess.DEVNULL).stdout

    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    if not path.exists():
        keytool("-genkeypair", "-keyalg", "RSA", "-keysize", "3072",
                "-sigalg", "SHA256withRSA", "-validity", "14610",
                "-dname", "CN=Sergio López Ruiz, OU=Instant Android")
    der = keytool("-exportcert")
    pem = b"-----BEGIN CERTIFICATE-----\n" + b"".join(base64.b64encode(der[i:i+48])+b"\n" for i in range(0,len(der),48)) + b"-----END CERTIFICATE-----\n"
    return pem, hashlib.sha256(der).hexdigest()


def main():
    if os.getenv("CI") or not sys.stdin.isatty():
        sys.exit("Ejecuta este programa en una terminal local interactiva.")
    if not all(shutil.which(x) for x in ("keytool", "gh")):
        sys.exit("Se necesita JDK 17+ (keytool) y GitHub CLI (gh) en PATH.")
    if os.getenv("GH_HOST", "github.com") != "github.com":
        sys.exit("Revisa GH_HOST. Debe ser github.com.")
    if gh("api", "user", "--jq", ".login").lower() != REPO.split("/")[0].lower():
        sys.exit("Usa gh auth login con la cuenta propietaria de Instant.")
    ref = gh("api", API + "/commits/main", "--jq", ".sha")
    tree = json.loads(gh("api", API + "/git/trees/" + ref + "?recursive=1"))
    if tree.get("truncated"):
        sys.exit("No se pudo comprobar el árbol completo.")
    published = any(item["path"] == CERT for item in tree["tree"])
    if published and not STORE.exists():
        sys.exit(f"Ya hay certificado. Restaura tu copia en {STORE}.")
    os.umask(0o077)
    print("Guarda la contraseña en tu gestor de contraseñas.")
    password = getpass.getpass("Contraseña del archivo PKCS12 (20+ caracteres ASCII): ")
    if len(password) < 20 or not password.isascii() or not password.isprintable() or password.strip() != password:
        sys.exit("Usa al menos 20 caracteres ASCII imprimibles sin espacios en los extremos.")
    if not STORE.exists() and password != getpass.getpass("Repite la contraseña: "):
        sys.exit("No coinciden.")
    pem, digest = certificate(STORE, password)
    if published:
        remote = base64.b64decode(gh("api", API + "/contents/" + CERT + "?ref=" + ref, "--jq", ".content"))
        if remote != pem:
            sys.exit("Certificado distinto. No se modificarán los secretos.")
    print("Archivo privado cifrado:", STORE)
    print("SHA-256 del certificado:", digest)
    print("Haz una copia de seguridad fuera del repositorio. Revisa el workflow de", REPO, ref)
    print("Se publicará el certificado, se guardarán el archivo y la contraseña en")
    print("Actions Secrets y se solicitará un release público de Instant.")
    if input("Escribe PUBLICAR para continuar: ") != "PUBLICAR":
        return
    if gh("api", API + "/commits/main", "--jq", ".sha") != ref:
        sys.exit("main ha cambiado. Revisa los cambios y repite.")
    if not published:
        payload = dict(message="Publish Instant Android signing certificate",
                       content=base64.b64encode(pem).decode(), branch="main")
        result = json.loads(gh("api", "-X", "PUT", API + "/contents/" + CERT,
                               "--input", "-", data=json.dumps(payload).encode()))
        ref = result["commit"]["sha"]
    if gh("api", API + "/commits/main", "--jq", ".sha") != ref:
        sys.exit("main ha cambiado. Revisa los cambios y repite.")
    gh("secret", "set", "INSTANT_STORE_B64", "-R", REPO,
       data=base64.b64encode(STORE.read_bytes()))
    gh("secret", "set", "INSTANT_STORE_PASSWORD", "-R", REPO, data=password.encode())
    gh("workflow", "run", "release.yml", "-R", REPO, "--ref", "main")
    print(f"https://github.com/{REPO}/actions/workflows/release.yml")
    print(f"https://github.com/{REPO}/releases/latest/download/Instant.apk")


if __name__ == "__main__":
    main()
