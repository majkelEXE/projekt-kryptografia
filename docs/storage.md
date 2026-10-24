# Storage module

## Scope

Reading local documents and detached DER-encoded ECDSA signatures for verification,
exporting signatures, and importing and exporting PEM-encoded public keys.

## Current implementation

- complete documents loaded into memory as raw bytes
- string and `PathLike` paths supported
- empty files and binary content preserved without decoding or normalization
- detached ECDSA signatures exported as raw DER bytes
- signature files loaded as raw bytes with DER encoding validation
- DER encoding checked before creating the signature file
- existing output files never overwritten
- signature files contain only DER signature bytes
- public keys exported as PEM using SubjectPublicKeyInfo, including curve information
- PEM public keys imported on P-256, P-384 and P-521
- malformed keys, non-EC public keys and unsupported curves rejected during import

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

### `read_signature`

Reads a DER-encoded ECDSA signature from a local file.

```python
read_signature(
    path: str | PathLike[str],
) -> bytes
```

| Parameter | Type | Description |
| --- | --- | --- |
| `path` | `str` or `PathLike[str]` | Path to the signature file, for example `document.pdf.sig`. |

**Returns:** The signature as bytes after validating DER encoding.

**Errors:** Raises `ValueError` for empty or malformed DER signatures.
Propagates filesystem errors such as `FileNotFoundError`, `IsADirectoryError`
and `PermissionError`. Unsupported path types raise `TypeError`.

**Security:** DER validation only checks the encoding. Pass the returned bytes
with the document bytes and a trusted public key to `verify()` to check signature
validity. The complete signature file is loaded into memory.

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

## Key functions

### `import_public_key`

Imports an ECDSA public key from a PEM file.

```python
import_public_key(
    path: str | PathLike[str],
) -> ec.EllipticCurvePublicKey
```

| Parameter | Type | Description |
| --- | --- | --- |
| `path` | `str` or `PathLike[str]` | Path to the PEM public key, for example `public.pem`. |

**Input constraints:** The file must contain a PEM-encoded EC public key matching supported curves.

**Returns:** An ECDSA public key object usable with `verify()` and
`public_key_to_fingerprint()`.

**Errors:** Raises `ValueError` for empty or malformed PEM, private-key PEM or
an unsupported curve. Raises `TypeError` for a loaded public key that is not
an EC key, or for an unsupported path type. Library `UnsupportedAlgorithm`
errors and filesystem errors such as `FileNotFoundError`, `IsADirectoryError`
and `PermissionError` propagate.

**Security:** Importing validates the key type and curve, but does not authenticate
the owner.

### `export_public_key`

Exports an ECDSA public key to a new PEM file using `client.app.storage.keys`.

```python
export_public_key(
    path: str | PathLike[str],
    public_key: ec.EllipticCurvePublicKey,
) -> None
```

| Parameter | Type | Description |
| --- | --- | --- |
| `path` | `str` or `PathLike[str]` | Destination for the public key, for example `public.pem`. |
| `public_key` | `ec.EllipticCurvePublicKey` | Public key corresponding to the signing private key. |

**Input constraints:** The destination must not exist and its parent directory
must already exist.

**Returns:** `None`. Writes a PEM-encoded SubjectPublicKeyInfo public key,
including curve information, with the `BEGIN PUBLIC KEY` header. The private
scalar is not included.

**Errors:** Raises `TypeError` when `public_key` is not an ECDSA public key,
including when a private key is supplied. Existing destinations raise
`FileExistsError`; other filesystem errors propagate. Unsupported path types
raise `TypeError`.

**Security:** Public keys can be shared, but their origin must be trusted before
verification. Exporting a key does not authenticate its owner.

## Tests

The storage tests cover reading documents without changing their content and
exporting signatures and public keys that remain usable after reloading from disk.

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

### Signature reading tests

- exported signatures read unchanged using string and `Path` paths
- reloaded signature verifies for the original document
- modified document and unrelated public key rejected after reading the signature
- empty and malformed DER signatures rejected without changing the file
- missing signature raises `FileNotFoundError`
- directory passed as a signature raises `IsADirectoryError`
- unsupported path types rejected

### Public-key export tests

- string and `Path` output paths supported
- P-256, P-384 and P-521 public keys preserved after PEM export and reload
- public-key fingerprint preserved after export and reload
- reloaded public key verifies the signature and rejects a modified document
- existing output file rejected and its contents preserved
- invalid public-key types and private keys rejected before file creation
- missing parent directory raises `FileNotFoundError`
- demo exports a matching signature and public key usable in a later process

### Public-key import tests

- exported P-256, P-384 and P-521 keys imported using string and `Path` paths
- imported key preserves the public coordinates, curve and fingerprint
- imported key verifies the signature and rejects a modified document
- empty and malformed PEM rejected without changing the file
- unsupported curves rejected
- RSA and Ed25519 public keys rejected
- private-key PEM rejected
- missing public key raises `FileNotFoundError`
- directory passed as a public key raises `IsADirectoryError`
- unsupported path types rejected

## Open discussion

- Signature files contain only the detached DER signature. The document, trusted
  public key and ECDSA/SHA-256 algorithm contract are supplied separately.
- The demo generates a new key on every run. There is no way to save the private key