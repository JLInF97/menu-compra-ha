"""Guías actuales: rutas y anclas reales; no son una prueba de descarga en HA."""
from collections import Counter
from pathlib import Path
import re
from urllib.parse import unquote, urlsplit

import pytest

ROOT = Path(__file__).resolve().parents[1]
GUIDES = [
    'README.md', 'INSTALACION.md', 'HA_TELEGRAM.md', 'ENLACE_AUTOMATICO.md',
    'menu_compra/README.md', 'menu_compra/DOCS.md', 'PRUEBAS.md', 'VERIFICACION.md',
]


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
    install = (ROOT / 'INSTALACION.md').read_text(encoding='utf-8')
    assert 'https://github.com/JLInF97/menu-compra-ha' in install
    assert 'blueprints/automation/menu_compra/telegram.yaml' in install
    assert '2026.11.1' in install
