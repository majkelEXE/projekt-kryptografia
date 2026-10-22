"""Generate ECDSA key pair"""

from cryptography.hazmat.primitives.asymmetric import ec


def generate_key_pair(
    curve: ec.EllipticCurve = ec.SECP256R1(),
) -> tuple[int, ec.EllipticCurvePublicKey]:
    """Return a new ECDSA key pair for the curve (P-256 by default)."""
    private_key = ec.generate_private_key(curve)
    private_key_value = private_key.private_numbers().private_value
    return private_key_value, private_key.public_key()