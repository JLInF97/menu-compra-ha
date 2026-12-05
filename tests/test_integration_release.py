"""Distribución actual de integración y procedencia real de módulos probados."""
import json
import os
from pathlib import Path
import sys
import zipfile

import pytest
import yaml
from packaging.version import Version

from tools.build_release import (APP_VERSION, INTEGRATION_VERSION, VERSION, ROOT, SOURCE_REQUIRED,
                                 build_archive, collect_files, integration_files, validate_source_archive)


def test_versions_are_independent_and_manifest_is_authoritative():
    manifest = json.loads((ROOT / 'custom_components/menu_compra/manifest.json').read_text(encoding='utf-8'))
    app = yaml.safe_load((ROOT / 'menu_compra/config.yaml').read_text(encoding='utf-8'))
    assert APP_VERSION == app['version']
    assert Version(APP_VERSION).release == (1, 1, 2)
    assert Version(APP_VERSION).pre in (('b', 2), None)
    assert VERSION == INTEGRATION_VERSION == manifest['version']
    version = Version(INTEGRATION_VERSION)
    assert str(version) == INTEGRATION_VERSION and version.release == (1, 3, 0)
    assert version.pre in (('b', 2), None)
    assert not version.local and not version.is_devrelease and not version.is_postrelease
    assert APP_VERSION != INTEGRATION_VERSION


def test_beta_guide_is_collected_for_sources_and_manual_integration_when_present(tmp_path):
    guide = tmp_path / 'BETA.md'
    guide.write_text('# Beta\n', encoding='utf-8')
    files = collect_files(tmp_path)
    assert guide in files and guide in integration_files(files, root=tmp_path)


def test_builder_reports_independent_versions_with_app_update_and_separate_packages(tmp_path, monkeypatch, capsys):
    from tools import build_release
    monkeypatch.setattr(sys, 'argv', ['build_release.py', '--output-dir', str(tmp_path)])
    build_release.main()
    report = json.loads(capsys.readouterr().out)
    assert report['app_version'] == APP_VERSION
    assert report['integration_version'] == report['version'] == INTEGRATION_VERSION
    assert report['requires_app_update'] is True
    assert {Path(item['archive']).name for item in report['artifacts']} == {
        f'menu-compra-ha-{APP_VERSION}-instalar.zip', f'menu-compra-ha-{INTEGRATION_VERSION}-integracion.zip',
        f'menu-compra-ha-{INTEGRATION_VERSION}.zip',
    }
    if (ROOT / 'BETA.md').is_file():
        for name, member in [(f'menu-compra-ha-{INTEGRATION_VERSION}.zip', 'menu-compra-ha/BETA.md'),
                             (f'menu-compra-ha-{INTEGRATION_VERSION}-integracion.zip', 'BETA.md')]:
            with zipfile.ZipFile(tmp_path / name) as archive:
                assert archive.read(member) == (ROOT / 'BETA.md').read_bytes()


def test_source_package_contains_hacs_guides_workflow_and_brand(tmp_path):
    output = tmp_path / 'source.zip'
    build_archive(output, collect_files(), prefix='menu-compra-ha/', kind='source')
    with zipfile.ZipFile(output) as archive:
        assert {'menu-compra-ha/' + name for name in SOURCE_REQUIRED} <= set(archive.namelist())
        assert json.loads(archive.read('menu-compra-ha/hacs.json'))['zip_release'] is False
        assert archive.read('menu-compra-ha/PUBLICAR.md') == (ROOT / 'PUBLICAR.md').read_bytes()
        promotion = ROOT / 'tools/promote_beta.py'
        if promotion.is_file():
            assert archive.read('menu-compra-ha/tools/promote_beta.py') == promotion.read_bytes()


def test_publication_tools_never_enter_app_installer(tmp_path):
    output = tmp_path / 'installer.zip'
    build_archive(output, [p for p in collect_files() if p.is_relative_to(ROOT / 'menu_compra')])
    with zipfile.ZipFile(output) as archive:
        assert all(name.startswith('menu_compra/') for name in archive.namelist())
        assert not any('PUBLICAR.md' in name or 'promote_beta' in name for name in archive.namelist())


@pytest.mark.parametrize('omitted', SOURCE_REQUIRED)
def test_source_validator_rejects_missing_distribution_metadata(tmp_path, omitted):
    output = tmp_path / 'incomplete-source.zip'
    files = [p for p in collect_files() if p.relative_to(ROOT).as_posix() != omitted]
    # Intencionadamente construir un ZIP sin validarlo para probar el rechazo.
    with zipfile.ZipFile(output, 'w') as archive:
        for path in files:
            archive.write(path, 'menu-compra-ha/' + path.relative_to(ROOT).as_posix())
    with pytest.raises(ValueError, match='Faltan archivos DENTRO'):
        validate_source_archive(output)


def test_manual_integration_package_contains_only_config_relative_component_and_guides(tmp_path):
    output = tmp_path / 'integration.zip'
    build_archive(output, integration_files(collect_files()), kind='ha')
    with zipfile.ZipFile(output) as archive:
        names = set(archive.namelist())
        assert {'INSTALACION.md', 'HA_TELEGRAM.md', 'ENLACE_AUTOMATICO.md', 'PUBLICAR.md', 'LICENSE',
                'blueprints/automation/menu_compra/telegram.yaml'} <= names
        assert all(name.startswith(('custom_components/menu_compra/', 'blueprints/automation/menu_compra/'))
                   or name in {'INSTALACION.md', 'HA_TELEGRAM.md', 'ENLACE_AUTOMATICO.md', 'BETA.md', 'PUBLICAR.md', 'LICENSE'} for name in names)
        assert 'hacs.json' not in names and 'api.py' not in names
        assert 'menu_compra/config.yaml' not in names


def test_telegram_compatibility_command_uses_current_builder_without_app_output(tmp_path, monkeypatch, capsys):
    from tools import build_telegram_update
    monkeypatch.setattr(sys, 'argv', ['build_telegram_update.py', '--output-dir', str(tmp_path)])
    build_telegram_update.main()
    report = json.loads(capsys.readouterr().out)
    assert report['integration_version'] == INTEGRATION_VERSION
    assert report['app_version'] == APP_VERSION
    assert report['requires_app_update'] is True  # Esta entrega repara también las dependencias de la app.
    assert report['real_home_assistant_tested'] is False
    assert {p.name for p in tmp_path.iterdir()} == {f'menu-compra-ha-{INTEGRATION_VERSION}-integracion.zip'}
    canonical = tmp_path / 'canonical.zip'
    build_archive(canonical, integration_files(collect_files()), kind='ha')
    assert canonical.read_bytes() == Path(report['archive']).read_bytes()


def test_pure_component_modules_are_loaded_from_requested_extraction():
    from test_ha_support import pure_module
    expected = Path(os.environ.get('MENU_COMPRA_TEST_COMPONENT_DIR') or str(ROOT / 'custom_components/menu_compra')).resolve()
    for name in ('api', 'actions', 'settings', 'telegram', 'discovery', 'telegram_listener'):
        module = pure_module(name)
        assert Path(module.__file__).resolve() == expected / (name + '.py')
    if os.environ.get('MENU_COMPRA_TEST_COMPONENT_DIR'):
        assert expected != (ROOT / 'custom_components/menu_compra').resolve(), 'La subsuite debe usar otro árbol extraído'


@pytest.mark.anyio
async def test_requested_component_runs_against_real_app_110():
    from test_ha_support import api, pure_module, real_backend
    actions = pure_module('actions')
    async with real_backend() as backend:
        assert isinstance(backend.client, api.BridgeClient)
        assert (await backend.client.health())['version'] == APP_VERSION
        added = await actions.execute(backend.client, 'add_shopping', {'name': 'Desde integración extraída'})
        assert added['shopping']['count'] == 1
        assert (await actions.execute(backend.client, 'get_shopping', {}))['count'] == 1


@pytest.fixture
def anyio_backend():
    return 'asyncio'


def test_verifier_starts_isolated_subsuite_with_explicit_component(tmp_path, monkeypatch):
    from tools import verify_release
    calls = []
    monkeypatch.setattr(verify_release.subprocess, 'run', lambda *args, **kwargs: calls.append((args, kwargs)))
    component = tmp_path / 'manual/custom_components/menu_compra'
    source = tmp_path / 'sources/menu-compra-ha'
    verify_release.verify_extracted_integration(component, source, tmp_path / 'evidence.xml')
    assert len(calls) == 1
    args, kwargs = calls[0]
    assert kwargs['env']['MENU_COMPRA_TEST_COMPONENT_DIR'] == str(component.resolve())
    assert kwargs['cwd'] == source.resolve() and kwargs['check'] is True
    assert args[0][:4] == [sys.executable, '-m', 'pytest', '-q']
    assert {'tests/test_ha_client.py', 'tests/test_ha_telegram.py',
            'tests/test_integration_release.py::test_pure_component_modules_are_loaded_from_requested_extraction',
            'tests/test_integration_release.py::test_requested_component_runs_against_real_app_110'} <= set(args[0])
