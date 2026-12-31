import stat

import pytest

from scripts.setup_secrets import setup


def test_private_repeatable_setup(tmp_path, capsys):
    directory = tmp_path / "secrets"
    setup(directory)
    admin = directory / "db_admin_password"
    app = directory / "db_app_password"
    original = admin.read_bytes(), app.read_bytes()
    assert len(set(original)) == 2
    setup(directory)
    assert original == (admin.read_bytes(), app.read_bytes())
    assert stat.S_IMODE(directory.stat().st_mode) == 0o700
    assert all(stat.S_IMODE(path.stat().st_mode) == 0o444 for path in (admin, app))
    assert capsys.readouterr() == ("", "")


def test_refuses_symlink(tmp_path):
    directory = tmp_path / "secrets"
    directory.mkdir()
    (directory / "db_admin_password").symlink_to(tmp_path / "outside")
    with pytest.raises(SystemExit, match="Unsafe"):
        setup(directory)
