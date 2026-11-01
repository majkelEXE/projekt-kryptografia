"""Share-file round trips, read bounds, permissions, and failure cleanup."""

import json
import os
import stat
from dataclasses import replace
from pathlib import Path

import pytest

from client.app.crypto.serialization import MAX_SHARE_JSON_BYTES, serialize_share
from client.app.storage.shares import export_share, read_share


@pytest.mark.parametrize("string_path", [False, True])
def test_share_file_round_trip(tmp_path, share, string_path):
    path = tmp_path / "share.json"
    argument = str(path) if string_path else path

    export_share(argument, share)

    assert read_share(argument) == share


@pytest.mark.skipif(os.name != "posix", reason="POSIX file permissions")
def test_export_uses_owner_only_permissions(tmp_path, share):
    path = tmp_path / "share.json"

    export_share(path, share)

    assert stat.S_IMODE(path.stat().st_mode) & ~0o600 == 0


def test_export_preserves_existing_file(tmp_path, share):
    path = tmp_path / "share.json"
    path.write_bytes(b"Existing output")

    with pytest.raises(FileExistsError):
        export_share(path, share)

    assert path.read_bytes() == b"Existing output"


def test_export_rejects_symlink(tmp_path, share):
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


@pytest.mark.parametrize("failure_stage", ["write", "close"])
def test_export_removes_failed_output(tmp_path, share, monkeypatch, failing_writer, failure_stage):
    path = tmp_path / "share.json"
    real_fdopen = os.fdopen

    def failing_fdopen(descriptor, mode):
        return failing_writer(real_fdopen(descriptor, mode), failure_stage)

    monkeypatch.setattr("client.app.storage.shares.os.fdopen", failing_fdopen)

    with pytest.raises(OSError, match=f"Simulated {failure_stage} failure"):
        export_share(path, share)

    assert not path.exists()


def test_read_validates_share_values(tmp_path, share):
    path = tmp_path / "share.json"
    payload = json.loads(serialize_share(share))
    payload["x"] = "0"
    path.write_text(json.dumps(payload), encoding="utf-8")

    with pytest.raises(ValueError):
        read_share(path)


def test_oversized_share_is_rejected_without_unbounded_read(tmp_path, monkeypatch):
    path = tmp_path / "share.json"
    path.write_bytes(b" " * (MAX_SHARE_JSON_BYTES + 1))
    real_open = Path.open

    class BoundedReader:
        def __init__(self, source):
            self.source = source

        def __enter__(self):
            return self

        def __exit__(self, *args):
            self.source.close()

        def read(self, size=-1):
            assert 0 < size <= MAX_SHARE_JSON_BYTES + 1, "Share reads must be bounded"
            return self.source.read(size)

    def bounded_open(destination, mode="r", *args, **kwargs):
        source = real_open(destination, mode, *args, **kwargs)
        if destination == path and mode == "rb":
            return BoundedReader(source)
        return source

    monkeypatch.setattr(Path, "open", bounded_open)

    with pytest.raises(ValueError, match="size limit"):
        read_share(path)
