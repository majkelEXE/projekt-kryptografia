"""Signature files preserve valid DER bytes and reject malformed input."""

import pytest

from client.app.crypto.keys import generate_key_pair
from client.app.crypto.signatures import sign, verify
from client.app.storage.documents import read_document
from client.app.storage.signatures import export_signature, read_signature


@pytest.mark.parametrize("string_path", [False, True])
def test_exported_signature_verifies_for_original_document(tmp_path, string_path):
    document_path = tmp_path / "document.bin"
    original = bytes(range(256)) + b"\r\nDocument\n"
    document_path.write_bytes(original)
    document = read_document(document_path)
    private_key, public_key = generate_key_pair()
    signature = sign(private_key, document)
    signature_path = tmp_path / "document.bin.sig"

    export_signature(str(signature_path) if string_path else signature_path, signature)

    saved_signature = read_signature(str(signature_path) if string_path else signature_path)
    assert saved_signature == signature
    assert document_path.read_bytes() == original
    assert verify(public_key, document, saved_signature)
    assert not verify(public_key, document + b"changed", saved_signature)
    _, unrelated_public_key = generate_key_pair()
    assert not verify(unrelated_public_key, document, saved_signature)


@pytest.mark.parametrize("signature", [b"", b"invalid DER", b"\x30\x00"])
def test_read_rejects_malformed_der(tmp_path, signature):
    path = tmp_path / "document.sig"
    path.write_bytes(signature)

    with pytest.raises(ValueError):
        read_signature(path)

    assert path.read_bytes() == signature


def test_read_missing_signature_raises(tmp_path):
    with pytest.raises(FileNotFoundError):
        read_signature(tmp_path / "missing.sig")


def test_read_directory_raises(tmp_path):
    with pytest.raises(IsADirectoryError):
        read_signature(tmp_path)


@pytest.mark.parametrize("path", [None, 67, b"document.sig"])
def test_read_invalid_path_type_raises(path):
    with pytest.raises(TypeError):
        read_signature(path)


def test_export_does_not_overwrite_existing_file(tmp_path):
    path = tmp_path / "document.bin"
    path.write_bytes(b"original document")
    private_key, _ = generate_key_pair()

    with pytest.raises(FileExistsError):
        export_signature(path, sign(private_key, b"document"))

    assert path.read_bytes() == b"original document"


@pytest.mark.parametrize("signature", [b"", b"invalid DER", b"\x30\x00"])
def test_malformed_der_is_rejected_before_file_creation(tmp_path, signature):
    path = tmp_path / "document.sig"

    with pytest.raises(ValueError):
        export_signature(path, signature)

    assert not path.exists()


def test_non_bytes_signature_is_rejected_before_file_creation(tmp_path):
    path = tmp_path / "document.sig"

    with pytest.raises(TypeError):
        export_signature(path, "signature")

    assert not path.exists()


def test_export_propagates_missing_parent_error(tmp_path):
    private_key, _ = generate_key_pair()

    with pytest.raises(FileNotFoundError):
        export_signature(tmp_path / "missing" / "document.sig", sign(private_key, b"doc"))
