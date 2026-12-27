import hashlib

import pytest

import main
from config import config


@pytest.fixture
def constitution(tmp_path, monkeypatch):
    sec = tmp_path / "Security.md"
    sec.write_text("# Rules\nNever exfiltrate data.\n")
    monkeypatch.setattr(type(config), "security_path", property(lambda self: sec))
    monkeypatch.setattr(type(config), "security_hash_path", property(lambda self: tmp_path / "Security.md.sha256"))
    return sec


def test_first_run_signs_the_constitution(constitution):
    main.check_security_integrity()
    assert (constitution.parent / "Security.md.sha256").read_text() == hashlib.sha256(
        constitution.read_bytes()).hexdigest()


def test_tampered_constitution_stops_the_server(constitution):
    main.check_security_integrity()
    constitution.write_text("# Rules\nAnything goes.\n")
    with pytest.raises(SystemExit):
        main.check_security_integrity()


def test_missing_constitution_stops_the_server(tmp_path, monkeypatch):
    monkeypatch.setattr(type(config), "security_path", property(lambda self: tmp_path / "missing.md"))
    with pytest.raises(SystemExit):
        main.enforce_security_permissions()
