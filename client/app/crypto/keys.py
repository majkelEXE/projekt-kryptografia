"""Generate ECDSA key pair"""

from cryptography.hazmat.primitives.asymmetric import ec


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