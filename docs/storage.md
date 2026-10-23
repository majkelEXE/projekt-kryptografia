# Storage module

## Scope

Reading local documents as bytes for signing and signature verification, and
exporting detached DER-encoded ECDSA signatures.

## Current implementation

- complete documents loaded into memory as raw bytes
- string and `PathLike` paths supported
- empty files and binary content preserved without decoding or normalization
- detached ECDSA signatures exported as raw DER bytes
- DER encoding checked before creating the signature file
- existing output files never overwritten
- signature files contain only DER signature bytes

## Document functions

### `read_document`

Reads document bytes from a local file.

```python
read_document(
    path: str | PathLike[str],
) -> bytes
```

| Parameter | Type | Description |
| --- | --- | --- |
| `path` | `str` or `PathLike[str]` | Path to the document, for example a string or `pathlib.Path`. |

**Returns:** The complete file contents as bytes. An empty file returns `b""`.

**Errors:** Propagates file access errors such as `FileNotFoundError`,
`IsADirectoryError`, and `PermissionError`. Unsupported path types raise
`TypeError`.

**Security:** The complete file is loaded into memory, should be retained as long as needed.

## Signature functions

### `export_signature`

Exports a DER-encoded ECDSA signature to a new binary file using
`client.app.storage.signatures`.

```python
export_signature(
    path: str | PathLike[str],
    signature: bytes,
) -> None
```

| Parameter | Type | Description |
| --- | --- | --- |
| `path` | `str` or `PathLike[str]` | Destination for the signature, for example `document.pdf.sig`. |
| `signature` | `bytes` | DER-encoded ECDSA signature returned by `sign()`. |

**Input constraints:** The destination must not exist and its parent directory
must already exist. The signature must have valid DER encoding.

**Returns:** `None`. The signature bytes are written unchanged to the output file.

**Errors:** Raises `TypeError` for a non-bytes signature and `ValueError` for
malformed DER. Existing destinations raise `FileExistsError`; other filesystem
errors propagate. Unsupported path types raise `TypeError`.

**Security:** DER validation only checks the encoding, not if the signature is valid.

## Tests

The storage tests cover reading documents without changing their content and
exporting signatures that remain usable after reloading from disk.

### Document reading tests

- empty files, all byte values and mixed line endings preserved
- string and `Path` paths supported
- missing document raises `FileNotFoundError`
- directory passed as a document raises `IsADirectoryError`

### Signature export tests

- string and `Path` output paths supported
- exported signature bytes match the original signature
- original document bytes remain unchanged
- reloaded signature verifies for the original document
- modified document and unrelated public key rejected after reloading the signature
- existing output file rejected and its contents preserved
- empty and malformed DER signatures rejected before file creation
- non-bytes signature rejected before file creation
- missing parent directory raises `FileNotFoundError`

## Open discussion

- Signature files contain only the detached DER signature. The document, trusted
  public key and ECDSA/SHA-256 algorithm contract are supplied separately.
- Public-key export/import for verification in a later session is not implemented yet.
- Document size limits and signing-request bindings remain the responsibility of
  the calling application.
