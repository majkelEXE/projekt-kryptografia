"""Integration of document storage, SSS reconstruction, and signatures."""

from itertools import combinations

import pytest
from cryptography.hazmat.primitives.asymmetric import ec

from client.app.crypto.keys import (
    field_for_curve,
    int_to_private_key,
    private_key_to_value,
    public_key_to_fingerprint,
    validate_private_key,
)
from client.app.crypto.signatures import sign_bytes, verify_bytes
from client.app.crypto.sss import Share, reconstruct_secret, split_secret
from client.app.storage.documents import read_document


@pytest.mark.parametrize("curve", [ec.SECP256R1(), ec.SECP384R1(), ec.SECP521R1()])
@pytest.mark.parametrize("use_maximum_scalar", [False, True])
def test_read_reconstruct_sign_verify(tmp_path, curve, use_maximum_scalar):
    scalar = curve.group_order - 1 if use_maximum_scalar else 1
    original = int_to_private_key(scalar, curve)
    public_key = original.public_key()
    path = tmp_path / "document.bin"
    path.write_bytes(b"\x00\xff\r\nDocument\n")
    document = read_document(path)
    shares = split_secret(scalar, 3, 5, field_for_curve(curve),
                          public_key_to_fingerprint(public_key))

    for count in range(3, 6):
        for subset in combinations(shares, count):
            restored = int_to_private_key(reconstruct_secret(list(reversed(subset))), curve)
            assert private_key_to_value(restored) == scalar
            validate_private_key(restored, public_key)
            signature = sign_bytes(restored, document)
            assert verify_bytes(public_key, document, signature)
            assert not verify_bytes(public_key, document + b"changed", signature)

    for count in (1, 2):
        for subset in combinations(shares, count):
            with pytest.raises(ValueError, match="threshold"):
                reconstruct_secret(list(subset))


def test_corrupted_share_is_detected_by_public_key_validation():
    curve = ec.SECP256R1()
    public_key = int_to_private_key(5, curve).public_key()
    # y = 3*x + 5; changing the second y gives a different nonzero secret.
    shares = [Share(1, 8, 2, curve.group_order, "key"),
              Share(2, 12, 2, curve.group_order, "key")]
    restored = int_to_private_key(reconstruct_secret(shares), curve)
    with pytest.raises(ValueError, match="does not match"):
        validate_private_key(restored, public_key)
