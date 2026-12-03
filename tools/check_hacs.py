"""Comprobación local de distribución HACS; no sustituye a hacs/action.

HACS obtiene el contenido de custom_components/menu_compra desde el ref de
GitHub seleccionado. No usa nuestros ZIP de instalación manual, ni instala la
app de Supervisor o el blueprint. La comprobación remota oficial vive en
.github/workflows/hacs.yml y requiere publicar primero el commit/PR.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import re
import struct
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parents[1]
DOMAIN = "menu_compra"
COMPONENT_PATH = Path("custom_components") / DOMAIN


def read_json(path: Path) -> dict:
    """Leer un objeto JSON, nunca listas ni valores escalares."""
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise ValueError(f"{path.name}: se esperaba un objeto JSON")
    return value


def png_size(path: Path) -> tuple[int, int]:
    """Leer IHDR sin dependencias (la suite también decodifica con Pillow)."""
    header = path.read_bytes()[:24]
    if len(header) != 24 or header[:16] != b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR":
        raise ValueError(f"PNG inválido: {path.name}")
    return struct.unpack(">II", header[16:24])


def check(root: Path = ROOT) -> dict:
    """Validar contratos de este proyecto, no simular una instalación HACS."""
    hacs = read_json(root / "hacs.json")
    component = root / COMPONENT_PATH
    manifest = read_json(component / "manifest.json")
    if hacs.get("name") != "Menú y Compra":
        raise ValueError("hacs.json: name debe ser Menú y Compra")
    if hacs.get("content_in_root") is not False:
        raise ValueError("content_in_root debe ser false explícito")
    if hacs.get("zip_release") is not False:
        raise ValueError("zip_release debe ser false explícito")
    if hacs.get("homeassistant") != "2026.11.1":
        raise ValueError("homeassistant mínimo debe ser 2026.11.1")
    # Impedir que una opción nueva cambie silenciosamente el alcance de descarga.
    if set(hacs) != {"name", "content_in_root", "zip_release", "homeassistant"}:
        raise ValueError("hacs.json contiene opciones de distribución no revisadas")
    directories = sorted(path.name for path in (root / "custom_components").iterdir() if path.is_dir() and path.name != "__pycache__")
    if directories != [DOMAIN]:
        raise ValueError("HACS debe gestionar una sola integración: menu_compra")
    for name in ("domain", "documentation", "issue_tracker", "codeowners", "name", "version"):
        if not manifest.get(name):
            raise ValueError(f"manifest.json: falta {name}")
    if manifest["domain"] != DOMAIN or manifest["name"] != hacs["name"]:
        raise ValueError("manifest.json: identidad distinta de hacs.json")
    # Standalone: hacs.yml ejecuta este archivo sin instalar dependencias.
    # Subconjunto canónico PEP 440: x.y.z o x.y.z{a,b,rc}N; sin dev/local/post.
    number = r"(?:0|[1-9][0-9]*)"
    version_pattern = rf"{number}\.{number}\.{number}(?:(?:a|b|rc){number})?"
    if not isinstance(manifest["version"], str) or not re.fullmatch(version_pattern, manifest["version"]):
        raise ValueError("manifest.json: version debe ser x.y.z estable o prerelease PEP 440")
    if manifest.get("config_flow") is not True:
        raise ValueError("La integración debe conservar config_flow")
    if not isinstance(manifest["codeowners"], list) or not all(
        isinstance(owner, str) and re.fullmatch(r"@[\w-]+", owner) for owner in manifest["codeowners"]
    ):
        raise ValueError("manifest.json: codeowners inválidos")
    for name in ("documentation", "issue_tracker"):
        url = urlparse(manifest[name])
        if url.scheme != "https" or not url.netloc:
            raise ValueError(f"manifest.json: {name} debe ser una URL HTTPS")
    for required in ("__init__.py", "config_flow.py", "telegram_listener.py", "strings.json", "translations/es.json", "LICENSE"):
        if not (component / required).is_file():
            raise ValueError(f"Falta un archivo de la integración: {required}")
    if png_size(component / "brand/icon.png") != (256, 256):
        raise ValueError("brand/icon.png debe medir 256×256")
    if png_size(component / "brand/icon@2x.png") != (512, 512):
        raise ValueError("brand/icon@2x.png debe medir 512×512")
    logo_size = png_size(component / "brand/logo.png")
    if not 128 <= min(logo_size) <= 256:
        raise ValueError("brand/logo.png: el lado menor debe medir entre 128 y 256")
    files = sorted(
        path.relative_to(root).as_posix()
        for path in component.rglob("*")
        if path.is_file() and "__pycache__" not in path.parts and path.suffix not in {".pyc", ".pyo"}
    )
    if not files or any(not name.startswith(COMPONENT_PATH.as_posix() + "/") for name in files):
        raise ValueError("Alcance de descarga incorrecto")
    return {
        "validation": "local-project-contract (not hacs/action or HA installation)",
        "integration_version": manifest["version"],
        "minimum_homeassistant": hacs["homeassistant"],
        "source": "selected GitHub release ref, or default branch; not release ZIP assets",
        "component_path": COMPONENT_PATH.as_posix(),
        "app_installed": False,
        "blueprint_installed": False,
        "file_count": len(files),
        "files": files,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT, help="Raíz del checkout que se comprueba")
    args = parser.parse_args()
    try:
        report = check(args.root.resolve())
    except (ValueError, OSError, TypeError) as error:
        parser.exit(1, f"HACS local: {error}\n")
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
