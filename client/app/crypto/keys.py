"""Generate ECDSA key pair"""

from hashlib import sha256

from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat


_SUPPORTED_CURVES = {"secp256r1", "secp384r1", "secp521r1"}


def validate_curve(curve: ec.EllipticCurve) -> None:
    """Reject invalid curve arguments and curves unsupported by the project."""
    if not isinstance(curve, ec.EllipticCurve):
        raise TypeError("Curve must be an elliptic curve.")
    if curve.name not in _SUPPORTED_CURVES:
        raise ValueError(f"Unsupported elliptic curve: {curve.name}.")


def generate_key_pair(
    curve: ec.EllipticCurve = ec.SECP256R1(),
) -> tuple[ec.EllipticCurvePrivateKey, ec.EllipticCurvePublicKey]:
    """Return a new ECDSA key pair for supported curves (default P-256)."""
    validate_curve(curve)
    private_key = ec.generate_private_key(curve)
    return private_key, private_key.public_key()


def private_key_to_value(
    private_key: ec.EllipticCurvePrivateKey,
) -> int:
    """Convert a private key object to an integer."""
    if not isinstance(private_key, ec.EllipticCurvePrivateKey):
        raise TypeError("Private key must be an ECDSA private key.")
    return private_key.private_numbers().private_value


def int_to_private_key(
    private_value: int, curve: ec.EllipticCurve = ec.SECP256R1()
) -> ec.EllipticCurvePrivateKey:
    """Restore a private key for supported curves (default P-256)."""
    validate_curve(curve)
    return ec.derive_private_key(private_value, curve)


def field_for_curve(curve: ec.EllipticCurve) -> int:
    """Return the SSS field modulus matching a supported ECDSA curve."""
    validate_curve(curve)
    return curve.group_order


def public_key_to_fingerprint(
    public_key: ec.EllipticCurvePublicKey,
) -> str:
    """Return an SHA-256 fingerprint of an ECDSA public key."""
    if not isinstance(public_key, ec.EllipticCurvePublicKey):
        raise TypeError("Public key must be an ECDSA public key.")

    public_key_bytes = public_key.public_bytes(
        encoding=Encoding.X962,
        format=PublicFormat.UncompressedPoint,
    )
    fingerprint_input = public_key.curve.name.encode("ascii") + b":" + public_key_bytes
    return sha256(fingerprint_input).hexdigest()


def validate_private_key(
    private_key: ec.EllipticCurvePrivateKey,
    expected_public_key: ec.EllipticCurvePublicKey,
) -> None:
    """Reject a private key that does not match the expected public key."""
    if not isinstance(private_key, ec.EllipticCurvePrivateKey):
        raise TypeError("Private key must be an ECDSA private key.")
    if not isinstance(expected_public_key, ec.EllipticCurvePublicKey):
        raise TypeError("Expected public key must be an ECDSA public key.")
    if private_key.public_key().public_numbers() != expected_public_key.public_numbers():
        raise ValueError("Reconstructed key does not match the expected public key.")
