"""Guías actuales: rutas y anclas reales; no son una prueba de descarga en HA."""
from collections import Counter
from pathlib import Path
import re
from urllib.parse import unquote, urlsplit

import pytest
from tools.build_release import INTEGRATION_VERSION, APP_VERSION
from packaging.version import Version

ROOT = Path(__file__).resolve().parents[1]
GUIDES = [
    'README.md', 'INSTALACION.md', 'HA_TELEGRAM.md', 'ENLACE_AUTOMATICO.md', 'BETA.md', 'PUBLICAR.md',
    'menu_compra/README.md', 'menu_compra/DOCS.md', 'PRUEBAS.md', 'VERIFICACION.md',
]
CURRENT_BETA_GUIDES = ['README.md', 'BETA.md', 'HA_TELEGRAM.md', 'INSTALACION.md', 'ENLACE_AUTOMATICO.md']


def current_text(relative):
    """No confundir instrucciones actuales con el procedimiento histórico desplegable."""
    return (ROOT / relative).read_text(encoding='utf-8').split('<details>', 1)[0]


def github_anchors(text):
    """Anclas de encabezados Markdown habituales, incluidos sufijos por repetición."""
    anchors = set(re.findall(r'<a\s+(?:id|name)=[\"\']([^\"\']+)', text, flags=re.I))
    counts = Counter()
    in_fence = False
    for line in text.splitlines():
        if line.lstrip().startswith(('```', '~~~')):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        heading = re.match(r'^#{1,6}\s+(.+?)\s*#*$', line)
        if not heading:
            continue
        title = re.sub(r'\[([^]]+)\]\([^)]+\)', r'\1', heading[1])
        title = re.sub(r'<[^>]+>', '', title).lower()
        slug = re.sub(r'[^\w\s-]', '', title).replace(' ', '-')
        index = counts[slug]
        counts[slug] += 1
        anchors.add(slug + (f'-{index}' if index else ''))
    return anchors


@pytest.mark.parametrize('relative', GUIDES)
def test_current_guides_have_existing_relative_files_and_anchors(relative):
    page = ROOT / relative
    text = page.read_text(encoding='utf-8')
    failures = []
    for link in re.findall(r'\]\(([^)\s]+)(?:\s+[^)]*)?\)', text):
        url = urlsplit(link)
        if url.scheme or url.netloc:
            continue
        target = (page.parent / unquote(url.path)).resolve() if url.path else page
        if not target.is_relative_to(ROOT) or not target.is_file():
            failures.append((link, 'archivo inexistente o fuera del repositorio'))
        elif url.fragment and target.suffix == '.md':
            if unquote(url.fragment) not in github_anchors(target.read_text(encoding='utf-8')):
                failures.append((link, 'ancla inexistente'))
    assert not failures, (relative, failures)


@pytest.mark.parametrize('relative', ['README.md', 'INSTALACION.md', 'HA_TELEGRAM.md', 'ENLACE_AUTOMATICO.md'])
def test_current_installation_guides_do_not_deny_marketplace_distribution(relative):
    text = (ROOT / relative).read_text(encoding='utf-8').casefold()
    for obsolete in ('no se distribuye por hacs', 'es una integración personalizada, no hacs'):
        assert obsolete not in text
    assert 'marketplace' in text


def test_quickstart_distinguishes_versions_and_links_to_full_installation():
    readme = (ROOT / 'README.md').read_text(encoding='utf-8')
    assert re.search(r'(?<![\w.])1\.2\.1(?![\w.])', readme)
    assert re.search(r'(?<![\w.])1\.1\.1(?![\w.])', readme)  # Versiones estables actuales.
    assert '1.2.1b1' in readme and '1.1.1b1' in readme
    assert '(BETA.md)' in readme
    assert '`https://github.com/JLInF97/menu-compra-ha`' in readme
    assert '1.2.0' in readme and '1.1.0' in readme  # Procedencia histórica de actualización.
    assert '(INSTALACION.md)' in readme
    assert INTEGRATION_VERSION in readme
    # La app que ya funciona sirve para Telegram; eso no prohíbe empaquetar la app Beta.
    assert 'ya funcionando, sin actualizarla' in readme and '(PUBLICAR.md)' in readme
    assert 'habilita primero la entidad Pre-release' in readme
    assert 'reinicia Home Assistant Core' in readme
    install = (ROOT / 'INSTALACION.md').read_text(encoding='utf-8')
    assert 'https://github.com/JLInF97/menu-compra-ha' in install
    assert 'blueprints/automation/menu_compra/telegram.yaml' in install
    assert '2026.11.1' in install


@pytest.mark.parametrize('relative', ['README.md', 'BETA.md', 'HA_TELEGRAM.md'])
def test_current_telegram_docs_keep_compact_batch_scope_and_safety(relative):
    text = (ROOT / relative).read_text(encoding='utf-8')
    assert INTEGRATION_VERSION in text and '1.1.1' in text
    assert all(example in text for example in ('1ud', '2ud', '1.4kg'))
    assert '/comprar leche, 2 pan, 1,4 manzanas' in text
    assert 'parciales' in text and 'atómic' in text.casefold()
    assert '4096' in text and '100 botones' in text and 'conservador' in text
    assert 'paginación manual' in text and 'IDs' in text and 'contadores' in text and '±1' in text
    assert '(PUBLICAR.md)' in text
    assert 'blob/v1.2.1b1/BETA.md' in text  # Historia inmutable, no quickstart actual.


def test_telegram_docs_keep_snapshot_callbacks_and_existing_guards():
    text = (ROOT / 'HA_TELEGRAM.md').read_text(encoding='utf-8')
    assert 'El orden de filas y botones' in text and 'snapshot' in text
    assert 'tercer Marcar corresponde al tercer producto y muestra el mismo `#n` que su fila' in text
    assert 'No se usan posiciones que se vuelven a resolver sobre la lista actual; los IDs públicos solo identifican visualmente cada fila.' in text
    assert all(guard in text for guard in ('10 minutos', 'un solo uso', 'actor/chat/bot/tema', 'confirmación'))
    assert 'no son atómicas' in text or 'no ofrece revisión condicional/transacción' in text


@pytest.mark.parametrize('relative', CURRENT_BETA_GUIDES)
def test_current_beta_docs_distinguish_optional_app_channel_and_future_stable(relative):
    text = current_text(relative)
    assert APP_VERSION in text and INTEGRATION_VERSION in text
    if not Version(INTEGRATION_VERSION).is_prerelease:
        assert f'App estable {APP_VERSION}' in text and f'integración estable {INTEGRATION_VERSION}' in text
        assert 'sin `#beta`' in text and 'misma app normal' in text
        assert all(field in text for field in ('Supervisor', 'Marketplace', '/data', 'clave', 'entrada', 'REEMPLAZA', 'no mezcla', 'Telegram', 'reinicia Core'))
        assert 'Nunca la misma entidad/chats activos en dos entradas' in text
        assert 'no hereda' in text or 'entrada propios' in text
        return
    assert all(version in text for version in ('1.1.1', '1.2.1'))
    assert re.search(r'app estable\s+1\.1\.2\b', text)
    assert re.search(r'integración\s+1\.3\.0\b(?!b)', text)
    assert 'futura promoción' in text.casefold()
    assert '(PUBLICAR.md)' in text
    assert 'https://github.com/JLInF97/menu-compra-ha#beta' in text
    assert all(field in text for field in ('Supervisor', 'Marketplace', 'Beta', 'experimental', 'menu_compra'))
    assert '04d23e60' in text and '1872afc9' in text
    assert '1.1.1b1' in text and ('mismo origen' in text or 'ese mismo origen' in text)
    assert 'sin desinstalar' in text
    assert '/data' in text and 'clave' in text and 'entrada' in text
    assert 'no hereda' in text and ('autorización' in text or 'autoriza' in text)
    assert 'REEMPLAZA' in text and 'no fusiona' in text
    assert 'Telegram' in text and ('pausa' in text.casefold() or 'pausado' in text.casefold())
    assert 'misma entidad' in text or 'mismo bot/chat' in text
    assert 'Core' in text and 'reinici' in text.casefold()
    assert 'históric' in text and 'latest' in text and 'main' in text
    for obsolete in ('sin nuevo instalador de app', 'sin un instalador nuevo de app', 'app intacta para regresión'):
        assert obsolete not in text


@pytest.mark.parametrize('relative', CURRENT_BETA_GUIDES)
def test_beta_docs_explain_production_fix_without_claiming_runtime_verification(relative):
    text = current_text(relative)
    assert all(dependency in text for dependency in ('OpenTelemetry API', '1.45.2', '1.46.0', '0.162.5'))
    assert 'lock completo de producción con hashes' in text
    assert 'esquema' in text and 'API' in text
    assert f'menu-compra-ha-{APP_VERSION}-instalar.zip' in text or f'instalador app {APP_VERSION}' in text
    assert 'SHA256SUMS' in text
    assert 'fixture' in text.casefold() and 'no certifica' in text.casefold()
    assert 'Core/Supervisor/Telegram' in text


def test_batch_and_callback_safety_remain_in_current_beta_instructions():
    for relative in ('README.md', 'BETA.md', 'HA_TELEGRAM.md'):
        text = current_text(relative)
        assert 'ordinales visibles' in text
        assert 'snapshot' in text and 'tercer Marcar' in text
        assert '20 productos' in text and 'antes de escribir' in text
        assert all(guard in text for guard in ('10 minutos', 'un solo uso', 'actor/chat/bot/tema', 'deduplicación', 'confirmación'))


def test_integration_changelog_keeps_previous_release_history():
    text = (ROOT / 'custom_components/menu_compra/CHANGELOG.md').read_text(encoding='utf-8')
    current, history = text.split('## 1.2.1 · estable', 1)
    assert '1.1.2b1' in current and '1.45.2' in current and 'SHA256SUMS' in current
    assert '1.1.2' in current and '1.3.0' in current
    assert '## 1.2.1b1 · BETA opt-in' in history
    assert '## 1.2.0 · Telegram nativo' in history
    assert 'app estable 1.1.1 y app Beta 1.1.1b1' in history
    assert '1.1.2b1' not in history  # No sustituir versiones históricas en bloque.
