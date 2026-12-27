"""One-time owner setup. Run locally, never in Actions."""
import argparse
import base64
import getpass
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import time
import subprocess
import sys

REPO = "Sergi-Lopez-Ruiz/Instant"
API = f"repos/{REPO}"
CERT = "signing/Instant.pem"
STORE = Path.home() / ".instant-signing" / "Instant.p12"


ROOT = Path(__file__).resolve().parents[1]
TOOLS = {}
WORKFLOW = API + "/actions/workflows/release.yml/runs"
ACTIONS_URL = f"https://github.com/{REPO}/actions/workflows/release.yml"


def find_tool(name):
    """Check actual executables, including common locations after a WinGet install."""
    candidates = []
    found = shutil.which(name)
    if found:
        candidates.append(Path(found))
    if os.name == "nt":
        for folder in os.environ.get("PATH", "").split(os.pathsep):
            if folder:
                candidates.append(Path(folder.strip('"')) / (name + ".exe"))
        if name == "keytool" and os.getenv("JAVA_HOME"):
            candidates.append(Path(os.environ["JAVA_HOME"]) / "bin/keytool.exe")
        for variable in ("ProgramFiles", "ProgramW6432", "LOCALAPPDATA"):
            if not os.getenv(variable):
                continue
            root = Path(os.environ[variable])
            if name == "gh":
                candidates.extend([root / "GitHub CLI/gh.exe", root / "Programs/GitHub CLI/gh.exe"])
            else:
                for pattern in ("Microsoft/jdk-*/bin/keytool.exe", "Java/jdk-*/bin/keytool.exe",
                                "Eclipse Adoptium/jdk-*/bin/keytool.exe",
                                "Google/Android Studio/jbr/bin/keytool.exe"):
                    candidates.extend(root.glob(pattern))
    for path in dict.fromkeys(candidates):
        if not path.is_absolute() or not path.is_file() or ROOT in path.resolve().parents:
            continue
        if os.name == "nt" and path.suffix.lower() != ".exe":
            continue
        try:
            cmd = [str(path), "-J-version" if name == "keytool" else "--version"]
            out = subprocess.check_output(cmd, stderr=subprocess.STDOUT, timeout=15)
        except (OSError, subprocess.SubprocessError):
            continue
        if name == "keytool":
            match = re.search(rb'version "(\d+)', out)
            if not match or int(match[1]) < 17:
                continue
        elif not out.startswith(b"gh version "):
            continue
        return str(path)


def dependencies(install, publish):
    print("Python", sys.version.split()[0])
    missing = []
    for name, package in (("gh", "GitHub.cli"), ("keytool", "Microsoft.OpenJDK.21")):
        if name == "gh" and not publish:
            continue
        path = find_tool(name)
        if not path and install:
            winget = shutil.which("winget.exe")
            if winget and input(f"¿Instalar {package} con WinGet? [s/N] ").strip().lower() == "s":
                subprocess.run([winget, "install", "--id", package, "--exact", "--source", "winget"])
                path = find_tool(name)
        if path:
            print(name, path)
            TOOLS[name] = path
        else:
            missing.append(package)
    if missing:
        sys.exit("Falta instalar " + ", ".join(missing) + ". Tras instalar, vuelve a abrir Instant.cmd.")


def release_tag(ref):
    config = base64.b64decode(gh("api", API + "/contents/build.gradle.kts?ref=" + ref,
                                 "--jq", ".content")).decode()
    version = re.search(r'(?m)^\s*versionName\s*=\s*"(\d+\.\d+\.\d+)"', config)
    if not version:
        sys.exit("No se pudo identificar la versión de main.")
    return "v" + version[1]


def dispatch(ref, tag):
    query = WORKFLOW + "?event=workflow_dispatch&head_sha=" + ref + "&per_page=10"
    def runs():
        return json.loads(gh("api", query))["workflow_runs"]
    before = runs()
    if any(run["status"] != "completed" for run in before):
        sys.exit("Ya hay una publicación en curso. Consulta " + ACTIONS_URL)
    previous = {run["id"] for run in before}
    gh("workflow", "run", "release.yml", "-R", REPO, "--ref", "main")
    print("Publicación solicitada.", ACTIONS_URL, flush=True)
    for _ in range(20):
        time.sleep(3)
        new = [run for run in runs() if run["id"] not in previous]
        if new:
            break
    else:
        sys.exit("No se pudo localizar la ejecución. Comprueba Actions antes de repetir.")
    run = new[0]
    print(run["html_url"], flush=True)
    for _ in range(180):
        status = json.loads(gh("api", API + "/actions/runs/" + str(run["id"])))
        if status["status"] == "completed":
            if status["conclusion"] != "success":
                sys.exit("Ha fallado la publicación. Revisa " + run["html_url"])
            break
        time.sleep(10)
    else:
        sys.exit("Tiempo de espera agotado. Comprueba la publicación en " + run["html_url"])
    release = json.loads(gh("api", API + "/releases/tags/" + tag))
    if release["draft"] or not any(a["name"] == "Instant.apk" and a["size"] > 0
                                   for a in release["assets"]):
        sys.exit("No se pudo confirmar la publicación de Instant.apk.")
    print("APK publicado:", release["html_url"])
    if os.name == "nt":
        os.startfile(f"https://github.com/{REPO}/releases/tag/{tag}")


def gh(*args, data=None):
    return subprocess.run([TOOLS["gh"], *args], input=data, stdout=subprocess.PIPE,
                          check=True).stdout.decode("utf-8").strip()


def certificate(path, password):
    def keytool(*args):
        return subprocess.run(
            ["keytool", *args, "-alias", "instant", "-keystore", str(path),
             "-storetype", "PKCS12", "-storepass:env", "INSTANT_PASS"],
            env=dict(os.environ, INSTANT_PASS=password), check=True,
            stdout=subprocess.PIPE, stdin=subprocess.DEVNULL).stdout

    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    if path.is_symlink():
        sys.exit("El archivo de clave es un enlace. Revisa el destino.")
    if not path.exists():
        keytool("-genkeypair", "-keyalg", "RSA", "-keysize", "3072",
                "-sigalg", "SHA256withRSA", "-validity", "14610",
                "-dname", "CN=Sergio López Ruiz, OU=Instant Android")
    der = keytool("-exportcert")
    pem = b"-----BEGIN CERTIFICATE-----\n" + b"".join(
        base64.b64encode(der[i:i+48]) + b"\n" for i in range(0, len(der), 48)
    ) + b"-----END CERTIFICATE-----\n"
    return pem, hashlib.sha256(der).hexdigest()


def export_local(pem, digest):
    java = Path(TOOLS["keytool"]).with_name("java.exe" if os.name == "nt" else "java")
    public = subprocess.check_output(
        [str(java), str(ROOT / "scripts/ExportPublic.java")], input=pem)
    files = {"Instant.pem": pem, "Instant-public.pem": public,
             "certificate.sha256": (digest + "\n").encode("ascii")}
    for name, data in files.items():
        dest = STORE.parent / name
        if dest.is_symlink() or (dest.exists() and dest.read_bytes() != data):
            sys.exit(f"Archivo diferente en {dest}. No se ha sobrescrito.")
        if not dest.exists():
            with dest.open("xb") as f:
                f.write(data)
    print("Guarda esta carpeta en un lugar privado:", STORE.parent)
    print("Instant.p12 contiene la clave privada cifrada. Guarda la contraseña por separado.")
    print("Huella SHA-256 del certificado:", digest)


def check_github():
    if os.getenv("GH_HOST", "github.com") != "github.com":
        sys.exit("Revisa GH_HOST. Debe ser github.com.")
    if subprocess.run([TOOLS["gh"], "auth", "status", "--hostname", "github.com"],
                      stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL).returncode:
        subprocess.run([TOOLS["gh"], "auth", "login", "--hostname", "github.com",
                        "--web", "--git-protocol", "https"], check=True)
    if gh("api", "user", "--jq", ".login").lower() != REPO.split("/")[0].lower():
        sys.exit("Usa gh auth login con la cuenta propietaria de Instant.")
    ref = gh("api", API + "/commits/main", "--jq", ".sha")
    tag = release_tag(ref)
    if tag in gh("api", API + "/releases", "--paginate", "--jq", ".[].tag_name").splitlines():
        print(f"{tag} ya existe. No se han cambiado las claves ni los secretos.")
        print(f"https://github.com/{REPO}/releases/tag/{tag}")
        sys.exit(0)
    tree = json.loads(gh("api", API + "/git/trees/" + ref + "?recursive=1"))
    if tree.get("truncated"):
        sys.exit("No se pudo comprobar el árbol completo.")
    published = any(item["path"] == CERT for item in tree["tree"])
    if published and not STORE.exists():
        sys.exit(f"Ya hay certificado. Restaura tu copia en {STORE}.")
    return ref, published, tag


def main():
    parser = argparse.ArgumentParser()
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--check", action="store_true")
    modes.add_argument("--local", action="store_true")
    modes.add_argument("--publish", action="store_true")
    args = parser.parse_args()
    if args.check:
        dependencies(False, True)
        return
    if os.getenv("CI") or not sys.stdin.isatty():
        sys.exit("Ejecuta este programa en una terminal local interactiva.")
    dependencies(os.name == "nt", args.publish)
    if args.publish:
        ref, published, tag = check_github()
    os.umask(0o077)
    if STORE.exists():
        print("Se reutilizará la clave existente en", STORE)
    elif (ROOT / CERT).exists() or any((STORE.parent / f).exists()
                                       for f in ("Instant.pem", "Instant-public.pem", "certificate.sha256")):
        sys.exit(f"Ya hay un certificado. Restaura tu archivo privado en {STORE}.")
    else:
        print("Se creará una clave nueva en", STORE)
        print("Si ya usabas una clave de Instant en otro equipo, cancela y restaura la anterior.")
    print("Guarda la contraseña en tu gestor de contraseñas.")
    password = getpass.getpass("Contraseña del archivo PKCS12 (20+ caracteres ASCII): ")
    if len(password) < 20 or not password.isascii() or not password.isprintable() or password.strip() != password:
        sys.exit("Usa al menos 20 caracteres ASCII imprimibles sin espacios en los extremos.")
    if not STORE.exists() and password != getpass.getpass("Repite la contraseña: "):
        sys.exit("No coinciden.")
    pem, digest = certificate(STORE, password)
    export_local(pem, digest)
    if not args.publish:
        if os.name == "nt":
            os.startfile(str(STORE.parent))
        return
    if published:
        remote = base64.b64decode(gh("api", API + "/contents/" + CERT + "?ref=" + ref, "--jq", ".content"))
        if remote != pem:
            sys.exit("Certificado distinto. No se modificarán los secretos.")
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
    dispatch(ref, tag)


if __name__ == "__main__":
    try:
        main()
    except (KeyboardInterrupt, EOFError):
        sys.exit("Operación cancelada.")
    except subprocess.CalledProcessError as e:
        if "keytool" in Path(e.cmd[0]).name:
            sys.exit("No se pudo abrir o generar la clave. Comprueba la contraseña y el JDK.")
        sys.exit(f"Error al ejecutar {Path(e.cmd[0]).name}. Revisa el mensaje anterior.")
    except OSError as e:
        sys.exit(f"No se pudo completar la operación: {e}")
