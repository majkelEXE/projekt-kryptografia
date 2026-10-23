"""Exported public keys preserve key identity and can verify signatures."""

import pytest
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.hazmat.primitives.serialization import load_pem_public_key

from client.app.crypto.keys import generate_key_pair, public_key_to_fingerprint
from client.app.crypto.signatures import sign, verify
from client.app.storage.keys import export_public_key


@pytest.mark.parametrize("curve", [ec.SECP256R1(), ec.SECP384R1(), ec.SECP521R1()])
@pytest.mark.parametrize("string_path", [False, True])
def test_exported_public_key_preserves_identity_and_verifies(tmp_path, curve, string_path):
    private_key, public_key = generate_key_pair(curve)
    path = tmp_path / "public.pem"
    document = b"\x00\xffDocument\r\n"
    signature = sign(private_key, document)

    export_public_key(str(path) if string_path else path, public_key)

    encoded = path.read_bytes()
    assert encoded.startswith(b"-----BEGIN PUBLIC KEY-----\n")
    assert encoded.endswith(b"-----END PUBLIC KEY-----\n")
    loaded = load_pem_public_key(encoded)
    assert isinstance(loaded, ec.EllipticCurvePublicKey)
    assert loaded.public_numbers() == public_key.public_numbers()
    assert public_key_to_fingerprint(loaded) == public_key_to_fingerprint(public_key)
    assert verify(loaded, document, signature)
    assert not verify(loaded, document + b"changed", signature)


def test_export_does_not_overwrite_existing_file(tmp_path):
    _, public_key = generate_key_pair()
    path = tmp_path / "public.pem"
    path.write_bytes(b"existing file")

    with pytest.raises(FileExistsError):
        export_public_key(path, public_key)

    assert path.read_bytes() == b"existing file"


@pytest.mark.parametrize("public_key", [None, "public key", b"public key", 67])
def test_invalid_public_key_rejected_before_file_creation(tmp_path, public_key):
    path = tmp_path / "public.pem"

    with pytest.raises(TypeError, match="ECDSA public key"):
        export_public_key(path, public_key)

    assert not path.exists()


def test_private_key_rejected_before_file_creation(tmp_path):
    private_key, _ = generate_key_pair()
    path = tmp_path / "public.pem"

    with pytest.raises(TypeError, match="ECDSA public key"):
        export_public_key(path, private_key)

    assert not path.exists()


def test_export_propagates_missing_parent_error(tmp_path):
    _, public_key = generate_key_pair()

    with pytest.raises(FileNotFoundError):
        export_public_key(tmp_path / "missing" / "public.pem", public_key)
