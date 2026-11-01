"""Integration of document bytes, serialized SSS shares, and ECDSA."""

import pytest
from cryptography.hazmat.primitives.asymmetric import ec

from client.app.crypto.keys import (
    field_for_curve,
    int_to_private_key,
    private_key_to_value,
    public_key_to_fingerprint,
    validate_private_key,
)
from client.app.crypto.serialization import deserialize_share, serialize_share
from client.app.crypto.signatures import sign, verify
from client.app.crypto.sss import reconstruct_secret, split_secret
from client.app.storage.documents import read_document


@pytest.mark.parametrize("curve", [ec.SECP256R1(), ec.SECP384R1(), ec.SECP521R1()])
@pytest.mark.parametrize("use_maximum_scalar", [False, True])
def test_serialized_shares_reconstruct_key_and_sign_document(tmp_path, curve, use_maximum_scalar):
    scalar = curve.group_order - 1 if use_maximum_scalar else 1
    original = ec.derive_private_key(scalar, curve)
    public_key = original.public_key()
    path = tmp_path / "document.bin"
    path.write_bytes(b"\x00\xff\r\nDocument\n")
    document = read_document(path)
    shares = split_secret(
        scalar, 3, 5, field_for_curve(curve), public_key_to_fingerprint(public_key)
    )
    selected = [deserialize_share(serialize_share(shares[index])) for index in (4, 0, 2)]

    restored = int_to_private_key(reconstruct_secret(selected), curve)

    assert private_key_to_value(restored) == scalar
    validate_private_key(restored, public_key)
    signature = sign(restored, document)
    assert verify(public_key, document, signature)
    assert not verify(public_key, document + b"changed", signature)
