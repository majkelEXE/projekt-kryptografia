"""Read document content as raw bytes"""

from os import PathLike
from pathlib import Path


def read_document(path: str | PathLike[str]) -> bytes:
    """Read a document as raw bytes. The complete file is loaded into memory.
    """
    return Path(path).read_bytes()
