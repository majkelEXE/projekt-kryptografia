"""Unencrypted share files preserve shares and never overwrite existing paths."""

import os
import stat
from dataclasses import replace

import pytest
from cryptography.hazmat.primitives.asymmetric import ec

from client.app.crypto.keys import field_for_curve
from client.app.crypto.serialization import MAX_SHARE_JSON_BYTES, serialize_share
from client.app.crypto.sss import Share
from client.app.storage.shares import export_share, read_share


@pytest.fixture
def share():
    return Share(1, 8, 2, field_for_curve(ec.SECP256R1()), "test-key")


@pytest.mark.parametrize("string_path", [False, True])
def test_export_and_read_share(tmp_path, share, string_path):
    path = tmp_path / "share.json"
    argument = str(path) if string_path else path

    export_share(argument, share)

    assert path.read_bytes() == serialize_share(share)
    assert read_share(argument) == share


@pytest.mark.skipif(os.name != "posix", reason="POSIX file permissions")
def test_export_uses_owner_only_permissions(tmp_path, share):
    path = tmp_path / "share.json"

    export_share(path, share)

    assert stat.S_IMODE(path.stat().st_mode) & ~0o600 == 0


def test_export_does_not_overwrite_existing_file(tmp_path, share):
    path = tmp_path / "share.json"
    path.write_bytes(b"existing content")

    with pytest.raises(FileExistsError):
        export_share(path, share)

    assert path.read_bytes() == b"existing content"


def test_export_does_not_follow_symlinks(tmp_path, share):
    target = tmp_path / "target.json"
    path = tmp_path / "share.json"
    path.symlink_to(target)

    with pytest.raises(FileExistsError):
        export_share(path, share)

    assert path.is_symlink()
    assert not target.exists()


def test_invalid_share_is_rejected_before_creating_file(tmp_path, share):
    path = tmp_path / "share.json"

    with pytest.raises(ValueError):
        export_share(path, replace(share, x=0))

    assert not path.exists()


def test_export_removes_partial_file_after_write_failure(tmp_path, share, monkeypatch):
    path = tmp_path / "share.json"
    real_fdopen = os.fdopen

    class FailingWriter:
        def __init__(self, descriptor, mode):
            self.output = real_fdopen(descriptor, mode)

        def __enter__(self):
            return self

        def __exit__(self, *args):
            self.output.close()

        def write(self, data):
            self.output.write(data[:10])
            raise OSError("Simulated write failure")

    monkeypatch.setattr("client.app.storage.shares.os.fdopen", FailingWriter)

    with pytest.raises(OSError, match="Simulated write failure"):
        export_share(path, share)

    assert not path.exists()


@pytest.mark.parametrize("encoded", [b"", b"not JSON", b" " * (MAX_SHARE_JSON_BYTES + 1)])
def test_read_rejects_invalid_or_oversized_files(tmp_path, encoded):
    path = tmp_path / "share.json"
    path.write_bytes(encoded)

    with pytest.raises(ValueError):
        read_share(path)

    assert path.read_bytes() == encoded


def test_missing_files_and_parent_directories_raise(tmp_path, share):
    with pytest.raises(FileNotFoundError):
        read_share(tmp_path / "missing.json")
    with pytest.raises(FileNotFoundError):
        export_share(tmp_path / "missing" / "share.json", share)


@pytest.mark.parametrize("path", [None, 67, b"share.json"])
def test_invalid_path_types_raise(path, share):
    with pytest.raises(TypeError):
        read_share(path)
    with pytest.raises(TypeError):
        export_share(path, share)
