"""Read and export detached ECDSA signatures as raw DER files."""

from os import PathLike
from pathlib import Path

from cryptography.hazmat.primitives.asymmetric.utils import decode_dss_signature


def read_signature(path: str | PathLike[str]) -> bytes:
    """Read DER-encoded signature bytes, rejecting malformed encoding."""
    signature = Path(path).read_bytes()
    decode_dss_signature(signature) # Check for valid DER encoding
    return signature


def export_signature(path: str | PathLike[str], signature: bytes) -> None:
    """Save a DER-encoded ECDSA signature without overwriting an existing file."""
    if not isinstance(signature, bytes):
        raise TypeError("Signature must be bytes.")
    # Check the encoding before creating a file; this does not verify the signature.
    decode_dss_signature(signature)
    with Path(path).open("xb") as output:
        output.write(signature)
