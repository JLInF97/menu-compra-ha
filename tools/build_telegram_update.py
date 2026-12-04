"""Empaqueta solo la integración actual, sin sustituir paquetes históricos.

Sustituye el empaquetador histórico 0.6.1 con el contrato actual de
build_release.py: ZIP relativo a /config con blueprint, guías y licencia.
HACS consume el tag GitHub (zip_release: false), no este ZIP manual.
--verify prueba módulos extraídos contra FastAPI/SQLite reales, no HA real.
Destino predeterminado build/dist; se rechazan dist/ y releases/ históricos.
"""
import argparse
import json
import os
from pathlib import Path
import sys
import tempfile
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools.build_release import (APP_VERSION, INTEGRATION_VERSION, REQUIRES_APP_UPDATE, build_archive, check_output_dir,  # noqa: E402
                                 collect_files, integration_files)
from tools.verify_release import verify_extracted_integration  # noqa: E402


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--verify', action='store_true')
    parser.add_argument('--output-dir', type=Path, default=ROOT / 'build' / 'dist')
    parser.add_argument('--evidence-dir', type=Path, default=ROOT / 'build' / 'release-evidence')
    args = parser.parse_args()
    output_dir = check_output_dir(args.output_dir)
    output = output_dir / f'menu-compra-ha-{INTEGRATION_VERSION}-integracion.zip'
    result = build_archive(output, integration_files(collect_files()), kind='ha')
    if args.verify:
        args.evidence_dir.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(prefix='mc-integration-', dir=os.environ.get('TMPDIR')) as directory:
            target = Path(directory)
            with zipfile.ZipFile(output) as archive:
                archive.extractall(target)
                for name in archive.namelist():
                    assert (target / name).read_bytes() == (ROOT / name).read_bytes()
            verify_extracted_integration(target / 'custom_components/menu_compra', ROOT,
                                         args.evidence_dir / 'pytest-integration-update.xml')
    print(json.dumps({**result, 'integration_version': INTEGRATION_VERSION, 'app_version': APP_VERSION,
                      'extracted_tests': args.verify, 'requires_app_update': REQUIRES_APP_UPDATE,
                      'real_home_assistant_tested': False}, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()