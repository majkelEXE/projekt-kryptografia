"""Generate ECDSA key pair"""

from hashlib import sha256

from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat


def generate_key_pair(
    curve: ec.EllipticCurve = ec.SECP256R1(),
) -> tuple[ec.EllipticCurvePrivateKey, ec.EllipticCurvePublicKey]:
    """Return a new ECDSA key pair for the curve (P-256 by default)."""
    private_key = ec.generate_private_key(curve)
    return private_key, private_key.public_key()


def private_key_to_value(
    private_key: ec.EllipticCurvePrivateKey,
) -> int:
    """Convert a private key object to an integer."""
    return private_key.private_numbers().private_value


def public_key_to_fingerprint(
    public_key: ec.EllipticCurvePublicKey,
) -> str:
    """Return a stable SHA-256 fingerprint of an ECDSA public key."""
    if not isinstance(public_key, ec.EllipticCurvePublicKey):
        raise TypeError("Public key must be an ECDSA public key.")

    public_key_bytes = public_key.public_bytes(
        encoding=Encoding.X962,
        format=PublicFormat.UncompressedPoint,
    )
    fingerprint_input = public_key.curve.name.encode("ascii") + b":" + public_key_bytes
    return sha256(fingerprint_input).hexdigest()


def int_to_private_key(
    private_value: int, curve: ec.EllipticCurve = ec.SECP256R1()
) -> ec.EllipticCurvePrivateKey:
    """Convert an integer to a private key object for the curve (P-256 by default)."""
    return ec.derive_private_key(private_value, curve)


def validate_private_key(
    private_key: ec.EllipticCurvePrivateKey,
    expected_public_key: ec.EllipticCurvePublicKey,
) -> None:
    """Reject a private key that does not match the expected public key."""
    if private_key.public_key().public_numbers() != expected_public_key.public_numbers():
        raise ValueError("Reconstructed key does not match the expected public key.")