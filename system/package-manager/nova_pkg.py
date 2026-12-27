#!/usr/bin/env python3

import argparse
import hashlib
import json
import os
import re
import shutil
import stat
import sys
import tempfile
import zipfile

from pathlib import Path, PurePosixPath
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

ROOT = Path("/opt/nova-tv-os")
PM_DIR = ROOT / "system/package-manager"
KEY_FILE = PM_DIR / "keys/repository.pub"
REGISTRY_DIR = PM_DIR / "data"
REGISTRY_FILE = REGISTRY_DIR / "installed.json"
INSTALL_DIR = ROOT / "apps/installed"

MAX_PACKAGE_SIZE = 100 * 1024 * 1024
MAX_FILE_SIZE = 20 * 1024 * 1024
APP_ID_PATTERN = re.compile(r"^[a-z0-9][a-z0-9-]{1,63}$")


def canonical_json(data):
    return json.dumps(
        data,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False
    ).encode("utf-8")


def load_registry():
    REGISTRY_DIR.mkdir(parents=True, exist_ok=True)

    if not REGISTRY_FILE.exists():
        return {}

    try:
        data = json.loads(REGISTRY_FILE.read_text())
        if not isinstance(data, dict):
            raise ValueError("Registro non valido")
        return data
    except (OSError, ValueError) as exc:
        raise RuntimeError(f"Impossibile leggere il registro: {exc}")


def save_registry(registry):
    REGISTRY_DIR.mkdir(parents=True, exist_ok=True)

    fd, temporary = tempfile.mkstemp(
        prefix="installed-",
        suffix=".tmp",
        dir=REGISTRY_DIR
    )

    try:
        with os.fdopen(fd, "w") as file:
            json.dump(registry, file, indent=2)
            file.flush()
            os.fsync(file.fileno())

        os.replace(temporary, REGISTRY_FILE)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)


def safe_relative_path(value):
    if not isinstance(value, str) or not value:
        raise ValueError("Percorso non valido")

    path = PurePosixPath(value)

    if path.is_absolute() or any(
        part in ("", ".", "..") for part in path.parts
    ):
        raise ValueError(f"Percorso non sicuro: {value}")

    if "\\" in value or "\x00" in value:
        raise ValueError(f"Percorso non valido: {value}")

    return path


def verify_package(package):
    package = Path(package)

    if not package.is_file():
        raise ValueError("Pacchetto inesistente")

    if package.stat().st_size > MAX_PACKAGE_SIZE:
        raise ValueError("Pacchetto troppo grande")

    if not KEY_FILE.is_file():
        raise RuntimeError(
            f"Chiave pubblica non trovata: {KEY_FILE}"
        )

    public_key = serialization.load_pem_public_key(
        KEY_FILE.read_bytes()
    )

    if not isinstance(public_key, Ed25519PublicKey):
        raise ValueError("La chiave repository non è Ed25519")

    with zipfile.ZipFile(package, "r") as archive:
        entries = archive.infolist()

        if len(entries) > 2000:
            raise ValueError("Troppi file nel pacchetto")

        names = [entry.filename for entry in entries]

        if len(names) != len(set(names)):
            raise ValueError("Il pacchetto contiene nomi duplicati")

        if "manifest.json" not in names:
            raise ValueError("manifest.json mancante")

        if "signature.ed25519" not in names:
            raise ValueError("Firma digitale mancante")

        manifest = json.loads(
            archive.read("manifest.json").decode("utf-8")
        )

        signature = archive.read("signature.ed25519")

        if len(signature) != 64:
            raise ValueError("Dimensione firma Ed25519 non valida")

        public_key.verify(signature, canonical_json(manifest))

        app_id = manifest.get("id")
        version = manifest.get("version")
        architecture = manifest.get("architecture")
        files = manifest.get("files")

        if not isinstance(app_id, str) or not APP_ID_PATTERN.fullmatch(app_id):
            raise ValueError("ID applicazione non valido")

        if not isinstance(version, str) or not re.fullmatch(
            r"[0-9A-Za-z.+-]{1,64}", version
        ):
            raise ValueError("Versione non valida")

        if architecture != "arm64":
            raise ValueError("Architettura non compatibile")

        if not isinstance(files, dict) or not files:
            raise ValueError("Elenco file mancante")

        expected = {"manifest.json", "signature.ed25519"}
        total_size = 0

        for relative, expected_hash in files.items():
            safe_relative_path(relative)

            archive_name = "payload/" + relative

            if archive_name not in names:
                raise ValueError(f"File mancante: {relative}")

            info = archive.getinfo(archive_name)

            if info.is_dir():
                raise ValueError(f"Non è un file: {relative}")

            mode = info.external_attr >> 16

            if stat.S_ISLNK(mode):
                raise ValueError(f"Collegamento simbolico vietato: {relative}")

            if info.file_size > MAX_FILE_SIZE:
                raise ValueError(f"File troppo grande: {relative}")

            total_size += info.file_size

            if total_size > MAX_PACKAGE_SIZE:
                raise ValueError("Dimensione totale eccessiva")

            content = archive.read(archive_name)
            actual_hash = hashlib.sha256(content).hexdigest()

            if not isinstance(expected_hash, str) or actual_hash != expected_hash:
                raise ValueError(f"Hash non valido: {relative}")

            expected.add(archive_name)

        if set(names) != expected:
            raise ValueError("Il pacchetto contiene file non dichiarati")

        return manifest


def install_package(package):
    manifest = verify_package(package)
    app_id = manifest["id"]

    registry = load_registry()
    destination = INSTALL_DIR / app_id

    if app_id in registry or destination.exists():
        raise RuntimeError("Applicazione già installata")

    INSTALL_DIR.mkdir(parents=True, exist_ok=True)

    staging = Path(tempfile.mkdtemp(
        prefix=f".{app_id}-",
        dir=INSTALL_DIR
    ))

    try:
        with zipfile.ZipFile(package, "r") as archive:
            for relative in manifest["files"]:
                safe = safe_relative_path(relative)
                target = staging.joinpath(*safe.parts)
                target.parent.mkdir(parents=True, exist_ok=True)

                with archive.open("payload/" + relative) as source:
                    with target.open("xb") as output:
                        shutil.copyfileobj(source, output)

                target.chmod(0o644)

        os.rename(staging, destination)

        registry[app_id] = {
            "name": manifest.get("name", app_id),
            "version": manifest["version"],
            "architecture": manifest["architecture"],
            "path": str(destination),
            "entrypoint": manifest.get("entrypoint"),
            "installed_by": "nova-package-manager"
        }

        try:
            save_registry(registry)
        except Exception:
            shutil.rmtree(destination, ignore_errors=True)
            raise

        print(f"Installazione completata: {app_id} {manifest['version']}")

    finally:
        if staging.exists():
            shutil.rmtree(staging, ignore_errors=True)


def uninstall_package(app_id):
    if not APP_ID_PATTERN.fullmatch(app_id):
        raise ValueError("ID applicazione non valido")

    registry = load_registry()

    if app_id not in registry:
        raise ValueError("Applicazione non installata")

    destination = INSTALL_DIR / app_id
    recorded_path = registry[app_id].get("path")

    if recorded_path != str(destination):
        raise RuntimeError("Percorso registro non valido")

    if destination.exists():
        shutil.rmtree(destination)

    del registry[app_id]
    save_registry(registry)

    print(f"Applicazione rimossa: {app_id}")


def list_packages():
    registry = load_registry()

    if not registry:
        print("Nessuna applicazione installata tramite Package Manager.")
        return

    for app_id, info in sorted(registry.items()):
        print(
            f"{app_id} | {info.get('version')} | "
            f"{info.get('name')}"
        )


def main():
    parser = argparse.ArgumentParser(
        description="Nova TV OS Package Manager"
    )

    commands = parser.add_subparsers(dest="command", required=True)

    verify = commands.add_parser("verify")
    verify.add_argument("package")

    install = commands.add_parser("install")
    install.add_argument("package")

    uninstall = commands.add_parser("uninstall")
    uninstall.add_argument("app_id")

    commands.add_parser("list")

    args = parser.parse_args()

    try:
        if args.command == "verify":
            manifest = verify_package(args.package)
            print("Firma e integrità verificate.")
            print(f"Applicazione: {manifest['id']}")
            print(f"Versione: {manifest['version']}")

        elif args.command == "install":
            install_package(args.package)

        elif args.command == "uninstall":
            uninstall_package(args.app_id)

        elif args.command == "list":
            list_packages()

    except Exception as exc:
        print(f"ERRORE: {exc}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
