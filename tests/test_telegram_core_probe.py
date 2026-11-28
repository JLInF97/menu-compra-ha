"""Contrato del probe aislado; la ejecución real de Core ocurre en su job CI."""
import ast
import importlib.util
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
CORE_IMAGE = 'ghcr.io/home-assistant/home-assistant@sha256:6785d1eca68747a524c156faae1b139ed415c07357386ae6fe17291986e59e82'


def test_real_core_probe_is_importable_without_installing_home_assistant_locally():
    spec = importlib.util.spec_from_file_location('isolated_core_probe_contract', ROOT / 'tools/check_ha_telegram.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    assert callable(module.run) and callable(module.main)


def test_real_core_probe_uses_real_core_modules_not_global_stubs_or_ast_wrappers():
    source = (ROOT / 'tools/check_ha_telegram.py').read_text(encoding='utf-8')
    tree = ast.parse(source)
    imports = {node.module for node in ast.walk(tree) if isinstance(node, ast.ImportFrom)}
    assert {'homeassistant.core', 'homeassistant.config_entries', 'homeassistant.helpers'} <= imports
    assert 'exec(compile(ast.' not in source
    for node in ast.walk(tree):
        if isinstance(node, ast.Assign):
            for target in node.targets:
                if isinstance(target, ast.Subscript) and ast.unparse(target.value) == 'sys.modules':
                    assert not ast.literal_eval(target.slice).startswith('homeassistant') if isinstance(target.slice, ast.Constant) else True


def test_core_probe_bootstraps_real_registry_dependencies_before_access():
    source = (ROOT / 'tools/check_ha_telegram.py').read_text(encoding='utf-8')
    assert source.index('loader.async_setup(hass)') < source.index('await loader.async_get_custom_components(hass)')
    assert source.index('await loader.async_get_custom_components(hass)') < source.index('await async_load_base_functionality(hass)')
    assert source.index('await async_load_base_functionality(hass)') < source.index('registry = er.async_get(hass)')
    assert 'await er.async_load(hass)' not in source
    assert source.index('await async_get_network(hass)') < source.index('session = async_get_clientsession(hass)')
    assert 'hass.data[DATA_RESOLVER] = resolver_fixture' in source
    assert "'loopback_dns_resolver_fixture': True" in source
    assert 'await session.close()' not in source
    assert 'await hass.async_stop(force=True)' in source
    assert 'assert session is None or session.closed' in source


def test_core_probe_workflow_is_pinned_isolated_and_retains_its_own_evidence():
    workflow = yaml.load((ROOT / '.github/workflows/ci.yml').read_text(encoding='utf-8'), Loader=yaml.BaseLoader)
    assert workflow['permissions'] == {'contents': 'read'}
    job = workflow['jobs']['telegram_core']
    run = next(step['run'] for step in job['steps'] if 'run' in step)
    for text in (CORE_IMAGE, '--network none', '--read-only', '--tmpfs /tmp:', '--entrypoint python',
                 '--volume "$PWD:/test:ro"', '/test/tools/check_ha_telegram.py', 'set -o pipefail'):
        assert text in run
    assert '--publish' not in run and '--network host' not in run and '--privileged' not in run
    artifact = next(step for step in job['steps'] if step.get('uses', '').startswith('actions/upload-artifact@'))
    assert artifact['with']['name'] == 'telegram-core-2026.11.1'
    assert artifact['if'] == 'always()'
