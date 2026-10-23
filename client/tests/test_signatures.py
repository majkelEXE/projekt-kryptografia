"""Tests of document integrity and ECDSA signature verification."""

import pytest
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import ec

from client.app.crypto.keys import generate_key_pair
from client.app.crypto.signatures import sign_bytes, verify_bytes


@pytest.mark.parametrize("document", [b"", b"document", bytes(range(256))])
def test_signature_verifies_with_library_and_wrapper(document):
    private_key, public_key = generate_key_pair()
    signature = sign_bytes(private_key, document)

    public_key.verify(signature, document, ec.ECDSA(hashes.SHA256()))
    assert verify_bytes(public_key, document, signature)


def test_changed_document_is_rejected():
    private_key, public_key = generate_key_pair()
    signature = sign_bytes(private_key, b"original")

    assert not verify_bytes(public_key, b"modified", signature)


def test_unrelated_public_key_is_rejected():
    private_key, _ = generate_key_pair()
    _, unrelated_public_key = generate_key_pair()
    signature = sign_bytes(private_key, b"document")

    assert not verify_bytes(unrelated_public_key, b"document", signature)


def test_modified_signature_is_rejected():
    private_key, public_key = generate_key_pair()
    signature = sign_bytes(private_key, b"document")
    modified = signature[:-1] + bytes([signature[-1] ^ 1])

    assert not verify_bytes(public_key, b"document", modified)


@pytest.mark.parametrize("signature", [b"", b"invalid DER", b"\x30\x00"])
def test_malformed_signature_is_rejected(signature):
    _, public_key = generate_key_pair()

    assert not verify_bytes(public_key, b"document", signature)


@pytest.mark.parametrize("value", [None, "document", bytearray(b"document")])
def test_non_bytes_document_is_rejected(value):
    private_key, public_key = generate_key_pair()

    with pytest.raises(TypeError):
        sign_bytes(private_key, value)
    with pytest.raises(TypeError):
        verify_bytes(public_key, value, b"signature")


def test_invalid_keys_and_signature_type_are_rejected():
    private_key, public_key = generate_key_pair()

    with pytest.raises(TypeError):
        sign_bytes(public_key, b"document")
    with pytest.raises(TypeError):
        verify_bytes(private_key, b"document", b"signature")
    with pytest.raises(TypeError):
        verify_bytes(public_key, b"document", "signature")


def test_verifies_signature_created_directly_by_library():
    private_key, public_key = generate_key_pair()
    document = b"independently signed document"
    signature = private_key.sign(document, ec.ECDSA(hashes.SHA256()))

    assert verify_bytes(public_key, document, signature)


def test_wrong_hash_algorithm_is_rejected():
    private_key, public_key = generate_key_pair()
    signature = private_key.sign(b"document", ec.ECDSA(hashes.SHA384()))

    assert not verify_bytes(public_key, b"document", signature)
