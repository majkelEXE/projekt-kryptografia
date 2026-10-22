"""Generate ECDSA key pair"""

from cryptography.hazmat.primitives.asymmetric import ec


def generate_key_pair(
    curve: ec.EllipticCurve = ec.SECP256R1(),
) -> tuple[ec.EllipticCurvePrivateKey, ec.EllipticCurvePublicKey]:
    """Return a new ECDSA key pair."""
    private_key = ec.generate_private_key(curve)
    return private_key, private_key.public_key()


def private_key_to_value(
    private_key: ec.EllipticCurvePrivateKey,
) -> int:
    """Convert a private key object to an integer."""
    return private_key.private_numbers().private_value