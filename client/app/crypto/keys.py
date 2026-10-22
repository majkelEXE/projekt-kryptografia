"""Generate ECDSA key pair"""

from cryptography.hazmat.primitives.asymmetric import ec


def generate_key_pair(
    curve: ec.EllipticCurve = ec.SECP256R1(),
) -> tuple[int, tuple[int, int]]:
    """Return private value and public point coordinates."""
    private_key = ec.generate_private_key(curve)
    public_key = private_key.public_key()

    private_value = private_key.private_numbers().private_value
    public_numbers = public_key.public_numbers()

    public_value = (public_numbers.x, public_numbers.y)

    return private_value, public_value