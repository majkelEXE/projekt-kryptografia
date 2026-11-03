"""CLI generation preserves existing files and cleans up failed exports."""

from hashlib import sha256
from pathlib import Path

import pytest

from client import demo


@pytest.mark.parametrize("directory_state", ["new", "empty", "with_files"])
def test_generation_accepts_new_and_existing_directories(tmp_path, directory_state):
    directory = tmp_path / "keyset"
    if directory_state != "new":
        directory.mkdir()
    if directory_state == "with_files":
        (directory / "notes.txt").write_bytes(b"Existing unrelated file")

    assert demo.main(["generate", str(directory), "--threshold", "3", "--shares", "5"]) == 0

    expected = {"public.pem", *(f"share-{index}.json" for index in range(1, 6))}
    if directory_state == "with_files":
        expected.add("notes.txt")
        assert (directory / "notes.txt").read_bytes() == b"Existing unrelated file"
    assert {path.name for path in directory.iterdir()} == expected


@pytest.mark.parametrize("existing_name", ["public.pem", "share-3.json"])
def test_generation_preserves_colliding_and_unrelated_files(tmp_path, existing_name):
    directory = tmp_path / "keyset"
    directory.mkdir()
    (directory / existing_name).write_bytes(b"Existing output")
    (directory / "notes.txt").write_bytes(b"Existing unrelated file")

    assert demo.main(["generate", str(directory)]) == 2

    assert {path.name for path in directory.iterdir()} == {existing_name, "notes.txt"}
    assert (directory / existing_name).read_bytes() == b"Existing output"
    assert (directory / "notes.txt").read_bytes() == b"Existing unrelated file"


def test_repeated_generation_preserves_existing_keyset(tmp_path):
    directory = tmp_path / "keyset"
    assert demo.main(["generate", str(directory)]) == 0
    original = {path.name: sha256(path.read_bytes()).digest() for path in directory.iterdir()}

    assert demo.main(["generate", str(directory)]) == 2

    current = {path.name: sha256(path.read_bytes()).digest() for path in directory.iterdir()}
    assert current == original


@pytest.mark.parametrize("directory_exists", [False, True])
def test_failed_public_key_export_cleans_only_new_outputs(
    tmp_path, fail_exclusive_output, directory_exists
):
    directory = tmp_path / "keyset"
    if directory_exists:
        directory.mkdir()
        (directory / "notes.txt").write_bytes(b"Existing unrelated file")
    fail_exclusive_output(directory / "public.pem")

    assert demo.main(["generate", str(directory)]) == 2

    if directory_exists:
        assert {path.name for path in directory.iterdir()} == {"notes.txt"}
        assert (directory / "notes.txt").read_bytes() == b"Existing unrelated file"
    else:
        assert not directory.exists()


@pytest.mark.parametrize("directory_exists", [False, True])
def test_failed_share_export_cleans_only_new_outputs(tmp_path, monkeypatch, directory_exists):
    directory = tmp_path / "keyset"
    if directory_exists:
        directory.mkdir()
        (directory / "notes.txt").write_bytes(b"Existing unrelated file")
    real_export_share = demo.export_share

    def failing_export(path, share):
        if path.name == "share-2.json":
            raise OSError("Simulated share export failure")
        real_export_share(path, share)

    monkeypatch.setattr(demo, "export_share", failing_export)

    assert demo.main(["generate", str(directory)]) == 2

    if directory_exists:
        assert {path.name for path in directory.iterdir()} == {"notes.txt"}
        assert (directory / "notes.txt").read_bytes() == b"Existing unrelated file"
    else:
        assert not directory.exists()


@pytest.mark.parametrize("threshold,shares", [(0, 5), (6, 5), (1, 0)])
def test_invalid_parameters_do_not_create_directory(tmp_path, threshold, shares):
    directory = tmp_path / "keyset"

    assert demo.main([
        "generate", str(directory), "--threshold", str(threshold), "--shares", str(shares),
    ]) == 2

    assert not directory.exists()


def test_generation_preserves_file_used_as_directory_path(tmp_path):
    path = tmp_path / "keyset"
    path.write_bytes(b"Existing file")

    assert demo.main(["generate", str(path)]) == 2

    assert path.read_bytes() == b"Existing file"


def test_failure_preserves_directory_created_by_another_process(tmp_path, monkeypatch):
    directory = tmp_path / "keyset"
    real_mkdir = Path.mkdir

    def concurrent_mkdir(path, *args, **kwargs):
        if path == directory:
            real_mkdir(path)
        return real_mkdir(path, *args, **kwargs)

    def failing_key_generation():
        raise OSError("Simulated key generation failure")

    monkeypatch.setattr(Path, "mkdir", concurrent_mkdir)
    monkeypatch.setattr(demo, "generate_key_pair", failing_key_generation)

    assert demo.main(["generate", str(directory)]) == 2

    assert directory.is_dir()
    assert list(directory.iterdir()) == []


def test_failure_removes_created_parent_directories(tmp_path, monkeypatch):
    parent = tmp_path / "new-parent"
    directory = parent / "nested" / "keyset"

    def failing_key_generation():
        raise OSError("Simulated key generation failure")

    monkeypatch.setattr(demo, "generate_key_pair", failing_key_generation)

    assert demo.main(["generate", str(directory)]) == 2

    assert not parent.exists()
    assert list(tmp_path.iterdir()) == []


def test_generation_creates_parent_directories_with_owner_only_access(tmp_path):
    parent = tmp_path / "new-parent"
    directory = parent / "keyset"

    assert demo.main(["generate", str(directory)]) == 0

    for path in (parent, directory):
        assert path.stat().st_mode & 0o077 == 0
