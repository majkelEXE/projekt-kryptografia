"""ECDSA interoperability, integrity, and API validation."""

import pytest
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.hazmat.primitives.asymmetric.utils import (
    decode_dss_signature,
    encode_dss_signature,
)

from client.app.crypto.signatures import sign, verify


@pytest.mark.parametrize("document", [b"", bytes(range(256)) + b"\r\nDocument\n"])
def test_signature_verifies_with_library_and_wrapper(key_pair, document):
    private_key, public_key = key_pair

    signature = sign(private_key, document)

    public_key.verify(signature, document, ec.ECDSA(hashes.SHA256()))
    assert verify(public_key, document, signature)


def test_changed_document_is_rejected(key_pair):
    private_key, public_key = key_pair
    signature = sign(private_key, b"original")

    assert not verify(public_key, b"modified", signature)


def test_unrelated_public_key_is_rejected(key_pair):
    private_key, _ = key_pair
    unrelated = ec.derive_private_key(69, ec.SECP256R1()).public_key()

    assert not verify(unrelated, b"document", sign(private_key, b"document"))


def test_modified_signature_with_valid_der_is_rejected(key_pair):
    private_key, public_key = key_pair
    r, s = decode_dss_signature(sign(private_key, b"document"))
    modified = encode_dss_signature(r, s + 1)

    assert not verify(public_key, b"document", modified)


@pytest.mark.parametrize("signature", [b"", b"\x30\x00"])
def test_malformed_signature_is_rejected(key_pair, signature):
    assert not verify(key_pair[1], b"document", signature)


@pytest.mark.parametrize("value", ["document", bytearray(b"document")])
def test_non_bytes_document_is_rejected(key_pair, value):
    private_key, public_key = key_pair

    with pytest.raises(TypeError):
        sign(private_key, value)
    with pytest.raises(TypeError):
        verify(public_key, value, b"signature")


@pytest.mark.parametrize("operation", ["sign-with-public-key", "verify-with-private-key", "text-signature"])
def test_invalid_key_roles_and_signature_type_are_rejected(key_pair, operation):
    private_key, public_key = key_pair

    with pytest.raises(TypeError):
        if operation == "sign-with-public-key":
            sign(public_key, b"document")
        elif operation == "verify-with-private-key":
            verify(private_key, b"document", b"signature")
        else:
            verify(public_key, b"document", "signature")


def test_verifies_signature_created_directly_by_library(key_pair):
    private_key, public_key = key_pair
    document = b"independently signed document"
    signature = private_key.sign(document, ec.ECDSA(hashes.SHA256()))

    assert verify(public_key, document, signature)


def test_wrong_hash_algorithm_is_rejected(key_pair):
    private_key, public_key = key_pair
    signature = private_key.sign(b"document", ec.ECDSA(hashes.SHA384()))

    assert not verify(public_key, b"document", signature)
