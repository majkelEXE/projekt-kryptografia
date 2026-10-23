"""Export ECDSA public keys as PEM files."""

from os import PathLike
from pathlib import Path

from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat


def export_public_key(
    path: str | PathLike[str], public_key: ec.EllipticCurvePublicKey
) -> None:
    """Save a public key as PEM without overwriting an existing file."""
    if not isinstance(public_key, ec.EllipticCurvePublicKey):
        raise TypeError("Public key must be an ECDSA public key.")
    encoded = public_key.public_bytes(
        encoding=Encoding.PEM,
        format=PublicFormat.SubjectPublicKeyInfo,
    )
    with Path(path).open("xb") as output:
        output.write(encoded)
