"""Read and export unencrypted share JSON files"""

import os
from contextlib import suppress
from os import PathLike
from pathlib import Path

from client.app.crypto.serialization import (
    MAX_SHARE_JSON_BYTES,
    deserialize_share,
    serialize_share,
)
from client.app.crypto.sss import Share


def read_share(path: str | PathLike[str]) -> Share:
    """Read a plaintext JSON file and validate its share."""
    with Path(path).open("rb") as source:
        encoded = source.read(MAX_SHARE_JSON_BYTES + 1)
    return deserialize_share(encoded)


def export_share(path: str | PathLike[str], share: Share) -> None:
    """Save plaintext JSON without overwriting files"""
    encoded = serialize_share(share)
    destination = Path(path)
    descriptor = os.open(destination, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    # Only clean up after exclusive creation has succeeded.
    try:
        output = os.fdopen(descriptor, "wb")
    except BaseException:
        os.close(descriptor)
        with suppress(OSError):
            destination.unlink(missing_ok=True)
        raise
    try:
        with output:
            output.write(encoded)
    except BaseException:
        # Keep the original error if cleanup fails.
        with suppress(OSError):
            destination.unlink(missing_ok=True)
        raise
