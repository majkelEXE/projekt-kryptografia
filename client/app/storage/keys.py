"""Import and export ECDSA public keys as PEM files."""

from contextlib import suppress
from os import PathLike
from pathlib import Path

from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.hazmat.primitives.serialization import (
    Encoding,
    PublicFormat,
    load_pem_public_key,
)

from client.app.crypto.keys import _validate_curve


def import_public_key(path: str | PathLike[str]) -> ec.EllipticCurvePublicKey:
    """Load a PEM public key on a supported ECDSA curve."""
    public_key = load_pem_public_key(Path(path).read_bytes())
    if not isinstance(public_key, ec.EllipticCurvePublicKey):
        raise TypeError("Public key must be an ECDSA public key.")
    _validate_curve(public_key.curve)
    return public_key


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
    destination = Path(path)
    # Only clean up after exclusive creation has succeeded.
    output = destination.open("xb")
    try:
        with output:
            output.write(encoded)
    except BaseException:
        with suppress(OSError):
            destination.unlink(missing_ok=True)
        raise
