"""Regresión: Dockerfile sin extensión debe viajar DENTRO del instalador."""
from pathlib import Path
import zipfile

import pytest

from tools.build_release import APP_VERSION, ROOT, REQUIRED, build_archive, collect_files, validate_archive


def test_extensionless_dockerfile_is_collected():
    assert ROOT / "menu_compra/Dockerfile" in collect_files()


def test_missing_dockerfile_inside_zip_is_rejected_even_if_source_exists(tmp_path):
    assert (ROOT / "menu_compra/Dockerfile").is_file()
    output = tmp_path / "roto.zip"
    with zipfile.ZipFile(output, "w") as archive:
        for relative in REQUIRED:
            if Path(relative).name != "Dockerfile":
                archive.write(ROOT / relative, relative)
    with pytest.raises(ValueError, match="DENTRO.*Dockerfile"):
        validate_archive(output)


def test_installer_zip_contains_required_files_at_exact_root(tmp_path):
    files = [ROOT / relative for relative in REQUIRED]
    output = tmp_path / "instalar.zip"
    result = build_archive(output, files)
    assert result["dockerfile_in_zip"] is True
    with zipfile.ZipFile(output) as archive:
        names = set(archive.namelist())
        assert set(REQUIRED) <= names
        assert "menu_compra/Dockerfile" in names
        assert "menu_compra/config.yaml" in names
        assert all(name.startswith("menu_compra/") for name in names)
        assert archive.getinfo("menu_compra/run.sh").external_attr >> 16 & 0o111


def test_source_archive_checks_required_paths_with_prefix(tmp_path):
    output = tmp_path / "fuentes.zip"
    build_archive(output, [ROOT / relative for relative in REQUIRED], prefix="menu-compra-ha/")
    assert validate_archive(output, "menu-compra-ha/") == len(REQUIRED)


@pytest.mark.parametrize('folder', ['dist', 'dist/nested', 'releases', 'releases/nested'])
def test_builder_refuses_historical_destinations_before_writing(tmp_path, folder):
    from tools.build_release import check_output_dir
    with pytest.raises(ValueError, match='históricos'):
        check_output_dir(tmp_path / folder, root=tmp_path)
    assert not (tmp_path / folder).exists()


def test_installer_cannot_silently_change_app_version(tmp_path):
    output = tmp_path / 'wrong-app.zip'
    with zipfile.ZipFile(output, 'w') as archive:
        for relative in REQUIRED:
            contents = (ROOT / relative).read_bytes()
            if relative == 'menu_compra/config.yaml':
                contents = contents.replace(APP_VERSION.encode(), b'99.0.0')
            archive.writestr(relative, contents)
    with pytest.raises(ValueError, match='Versión de app incorrecta'):
        validate_archive(output)
