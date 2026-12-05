"""Contratos locales HACS/Marketplace; no simulan hacs/action ni Home Assistant."""
from __future__ import annotations

import json
import re
import shutil
import subprocess
import sys

from PIL import Image
import pytest
import yaml

from tools.check_hacs import COMPONENT_PATH, ROOT, check, png_size
from tools.build_release import APP_VERSION, INTEGRATION_VERSION


@pytest.fixture
def checkout_fixture(tmp_path):
    """Copia local explícita para probar rechazos, sin API ni Supervisor ficticios."""
    shutil.copytree(ROOT / COMPONENT_PATH, tmp_path / COMPONENT_PATH, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
    shutil.copyfile(ROOT / "hacs.json", tmp_path / "hacs.json")
    return tmp_path


def test_local_distribution_contract_and_separate_versions():
    report = check()
    assert report["integration_version"] == INTEGRATION_VERSION
    assert report["minimum_homeassistant"] == "2026.11.1"
    assert report["app_installed"] is False
    assert report["blueprint_installed"] is False
    assert report["file_count"] == len(report["files"])
    assert all(name.startswith("custom_components/menu_compra/") for name in report["files"])
    assert "custom_components/menu_compra/brand/icon.png" in report["files"]
    assert not any(name.endswith((".pyc", ".pyo")) for name in report["files"])
    config = yaml.safe_load((ROOT / "menu_compra/config.yaml").read_text(encoding="utf-8"))
    assert config["version"] == APP_VERSION, "La app y la integración conservan versiones independientes"


@pytest.mark.parametrize("version", ["1.2.0", "1.2.1", "1.2.1b1", "1.2.1a2", "1.2.1rc1", "1.3.0b1", "1.3.0"])
def test_pep440_stable_and_prerelease_versions_are_accepted(checkout_fixture, version):
    target = checkout_fixture / COMPONENT_PATH / "manifest.json"
    manifest = json.loads(target.read_text(encoding="utf-8"))
    manifest["version"] = version
    target.write_text(json.dumps(manifest), encoding="utf-8")
    assert check(checkout_fixture)["integration_version"] == version


@pytest.mark.parametrize("version", [
    "not-a-version", "1.2.1bbanana", "1.2.1-beta.nope", "1.2.1b1b2", "1.2.1b1;evil",
    "1.2", "1.2.1.4", "1!1.2.1", "1.2.1+local", "1.2.1.dev1", "1.2.1.post1", 123, [], {},
])
def test_invalid_or_out_of_scope_versions_are_rejected(checkout_fixture, version):
    target = checkout_fixture / COMPONENT_PATH / "manifest.json"
    manifest = json.loads(target.read_text(encoding="utf-8"))
    manifest["version"] = version
    target.write_text(json.dumps(manifest), encoding="utf-8")
    with pytest.raises(ValueError, match="version"):
        check(checkout_fixture)


def test_approved_artwork_preserved_without_redesign():
    brand = ROOT / COMPONENT_PATH / "brand"
    with Image.open(ROOT / "artwork/icono-maestro.png") as master:
        expected = master.convert("RGBA").resize((256, 256), Image.Resampling.LANCZOS)
    with Image.open(brand / "icon.png") as icon:
        assert icon.format == "PNG"
        assert icon.size == (256, 256)
        assert icon.convert("RGBA").tobytes() == expected.tobytes()
    with Image.open(brand / "icon.png") as icon:
        icon.verify()
    # Los otros dos assets son copias exactas, no reinterpretaciones del diseño.
    for target, source in (("icon@2x.png", "app/static/icons/icon-512.png"), ("logo.png", "logo.png")):
        assert (brand / target).read_bytes() == (ROOT / "menu_compra" / source).read_bytes()
        with Image.open(brand / target) as image:
            assert image.format == "PNG"
            image.verify()


def test_official_workflow_is_pinned_read_only_and_skips_no_checks():
    # BaseLoader conserva 'on' como cadena según YAML 1.2/GitHub, no como booleano.
    workflow = yaml.load((ROOT / ".github/workflows/hacs.yml").read_text(encoding="utf-8"), Loader=yaml.BaseLoader)
    assert {"push", "pull_request", "schedule", "workflow_dispatch"} <= workflow["on"].keys()
    assert workflow["permissions"] == {"contents": "read"}
    steps = workflow["jobs"]["validate"]["steps"]
    external = [step for step in steps if "uses" in step]
    assert all(re.fullmatch(r"[^@]+@[0-9a-f]{40}", step["uses"]) for step in external)
    official = [step for step in external if step["uses"].startswith("hacs/action@")]
    assert len(official) == 1
    assert official[0]["uses"] == "hacs/action@d556e736723344f83838d08488c983a15381059a"
    assert official[0]["with"]["category"] == "integration"
    assert official[0]["with"]["comment"] == "false"
    assert "ignore" not in official[0]["with"]
    assert next(step for step in external if step["uses"].startswith("actions/checkout@"))["with"]["persist-credentials"] == "false"


@pytest.mark.parametrize("key,value", [
    ("content_in_root", True),
    ("zip_release", True),
    ("homeassistant", "2026.11.0"),
    ("filename", "menu-compra-integracion.zip"),
    ("content_in_root", "false"),
])
def test_reject_download_scope_and_minimum_version_drift(checkout_fixture, key, value):
    target = checkout_fixture / "hacs.json"
    manifest = json.loads(target.read_text(encoding="utf-8"))
    manifest[key] = value
    target.write_text(json.dumps(manifest), encoding="utf-8")
    with pytest.raises(ValueError):
        check(checkout_fixture)


def test_reject_second_integration(checkout_fixture):
    (checkout_fixture / "custom_components/other").mkdir()
    with pytest.raises(ValueError, match="una sola integración"):
        check(checkout_fixture)


@pytest.mark.parametrize("relative", ["brand/icon.png", "brand/logo.png", "manifest.json", "__init__.py", "telegram_listener.py", "translations/es.json"])
def test_reject_missing_distribution_files(checkout_fixture, relative):
    (checkout_fixture / COMPONENT_PATH / relative).unlink()
    with pytest.raises((OSError, ValueError)):
        check(checkout_fixture)


def test_reject_app_store_icon_wrong_size_for_core_brand(checkout_fixture):
    target = checkout_fixture / COMPONENT_PATH / "brand/icon.png"
    shutil.copyfile(ROOT / "menu_compra/icon.png", target)
    with pytest.raises(ValueError, match="256×256"):
        check(checkout_fixture)


def test_reject_invalid_png_header(tmp_path):
    target = tmp_path / "icon.png"
    target.write_bytes(b"not a PNG")
    with pytest.raises(ValueError, match="PNG inválido"):
        png_size(target)


def test_cli_returns_actual_local_report():
    result = subprocess.run([sys.executable, str(ROOT / "tools/check_hacs.py")], cwd=ROOT, text=True, encoding="utf-8", capture_output=True)
    assert result.returncode == 0, result.stderr
    report = json.loads(result.stdout)
    assert report["validation"] == "local-project-contract (not hacs/action or HA installation)"
    assert report["component_path"] == "custom_components/menu_compra"


def test_cli_works_without_site_packages_or_installed_dependencies():
    result = subprocess.run(
        [sys.executable, "-I", "-S", str(ROOT / "tools/check_hacs.py")],
        cwd=ROOT, text=True, encoding="utf-8", capture_output=True,
    )
    assert result.returncode == 0, result.stderr
    assert json.loads(result.stdout)["integration_version"] == INTEGRATION_VERSION


def test_cli_rejects_incomplete_checkout(tmp_path):
    result = subprocess.run(
        [sys.executable, str(ROOT / "tools/check_hacs.py"), "--root", str(tmp_path)],
        cwd=ROOT, text=True, encoding="utf-8", capture_output=True,
    )
    assert result.returncode == 1
    assert "HACS local:" in result.stderr
