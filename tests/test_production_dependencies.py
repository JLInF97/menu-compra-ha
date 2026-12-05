"""Contrato offline del lock de producción; las ruedas/HTTP se prueban aparte."""
import re
import subprocess
import sys
import zipfile

from packaging.requirements import Requirement
from packaging.utils import canonicalize_name
import pytest

from tools.build_release import ROOT, REQUIRED, build_archive, collect_files


def locked_requirements():
    text = (ROOT / 'menu_compra/requirements.lock').read_text(encoding='utf-8')
    text = text.replace('\\\n', ' ')
    result = {}
    for line in text.splitlines():
        if not line.strip() or line.lstrip().startswith('#'):
            continue
        requirement, *hashes = line.split('--hash=')
        parsed = Requirement(requirement.strip())
        name = canonicalize_name(parsed.name)
        assert name not in result, 'No duplicar versiones en este lock Python 3.12 universal'
        assert len(parsed.specifier) == 1 and next(iter(parsed.specifier)).operator == '=='
        assert hashes and all(re.fullmatch(r'sha256:[0-9a-f]{64}', value.strip()) for value in hashes)
        result[name] = parsed
    return result


def test_production_lock_is_complete_hashed_and_matches_direct_pins():
    locked = locked_requirements()
    # Cierre transitivo de las dependencias de runtime, no el entorno pytest/CI.
    assert set(locked) == {'annotated-doc', 'annotated-types', 'anyio', 'click', 'fastapi', 'h11',
                           'idna', 'opentelemetry-api', 'pydantic', 'pydantic-core', 'starlette',
                           'typing-extensions', 'typing-inspection', 'uvicorn'}
    for line in (ROOT / 'menu_compra/requirements.txt').read_text(encoding='utf-8').splitlines():
        if line.strip() and not line.startswith('#'):
            direct = Requirement(line)
            assert locked[canonicalize_name(direct.name)].specifier == direct.specifier
    assert str(locked['opentelemetry-api'].specifier) == '==1.45.2'
    assert str(locked['fastapi'].specifier) == '==0.162.5'
    dockerfile = (ROOT / 'menu_compra/Dockerfile').read_text(encoding='utf-8')
    assert 'COPY requirements.lock ./requirements.lock' in dockerfile
    assert 'pip install --no-cache-dir --require-hashes -r requirements.lock' in dockerfile
    assert 'pip install --no-cache-dir -r requirements.txt' not in dockerfile


def test_lock_is_collected_and_is_required_inside_actual_installer(tmp_path):
    relative = 'menu_compra/requirements.lock'
    assert relative in REQUIRED and ROOT / relative in collect_files()
    output = tmp_path / 'installer.zip'
    build_archive(output, [ROOT / name for name in REQUIRED])
    with zipfile.ZipFile(output) as archive:
        assert archive.read(relative) == (ROOT / relative).read_bytes()
    with pytest.raises(ValueError, match='DENTRO.*requirements.lock'):
        build_archive(tmp_path / 'missing-lock.zip', [ROOT / name for name in REQUIRED if name != relative])


def test_builder_version_discovery_needs_only_stdlib():
    result = subprocess.run([sys.executable, '-I', '-S', '-c',
        'import runpy,sys; scope=runpy.run_path(sys.argv[1]); print(scope["APP_VERSION"]); '
        'assert "yaml" not in sys.modules and "fastapi" not in sys.modules and "app.main" not in sys.modules',
        str(ROOT / 'tools/build_release.py')], capture_output=True, text=True, timeout=15, check=True)
    from tools.build_release import APP_VERSION
    assert result.stdout.strip() == APP_VERSION
