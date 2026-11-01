"""DER byte preservation, validation before creation, and overwrite protection."""

import pytest

from client.app.crypto.signatures import sign
from client.app.storage.signatures import export_signature, read_signature


@pytest.mark.parametrize("string_path", [False, True])
def test_signature_file_round_trip_preserves_exact_bytes(tmp_path, key_pair, string_path):
    signature = sign(key_pair[0], b"Document")
    path = tmp_path / "document.sig"
    argument = str(path) if string_path else path

    export_signature(argument, signature)

    assert read_signature(argument) == signature


@pytest.mark.parametrize("signature", [b"", b"\x30\x00"])
def test_read_rejects_malformed_der(tmp_path, signature):
    path = tmp_path / "document.sig"
    path.write_bytes(signature)

    with pytest.raises(ValueError):
        read_signature(path)


def test_export_preserves_existing_file(tmp_path, key_pair):
    path = tmp_path / "document.sig"
    path.write_bytes(b"Existing output")

    with pytest.raises(FileExistsError):
        export_signature(path, sign(key_pair[0], b"Document"))

    assert path.read_bytes() == b"Existing output"


def test_export_rejects_symlink_without_changing_target(tmp_path, key_pair):
    target = tmp_path / "target"
    target.write_bytes(b"Existing target")
    path = tmp_path / "document.sig"
    path.symlink_to(target)

    with pytest.raises(FileExistsError):
        export_signature(path, sign(key_pair[0], b"Document"))

    assert path.is_symlink()
    assert target.read_bytes() == b"Existing target"


@pytest.mark.parametrize("signature,error", [(b"", ValueError), (b"\x30\x00", ValueError), ("signature", TypeError)])
def test_invalid_signature_is_rejected_before_creating_file(tmp_path, signature, error):
    path = tmp_path / "document.sig"

    with pytest.raises(error):
        export_signature(path, signature)

    assert not path.exists()
