# Storage module

## Scope

Reading local documents, importing and exporting detached ECDSA signatures and
public keys, and reading and exporting plaintext SSS share files.

All functions accept `str` or `os.PathLike[str]` paths, including `pathlib.Path`.
Export functions create new files without overwriting existing destinations;
their parent directories must already exist. File extensions are conventions,
not validation rules.

## File representations

| Content | In Python | On disk |
| --- | --- | --- |
| Document | `bytes` | Original file bytes, with no decoding or normalization. |
| Signature | `bytes` | Detached DER-encoded ECDSA signature containing the signature integers `r` and `s`. |
| Public key | `ec.EllipticCurvePublicKey` | PEM-encoded SubjectPublicKeyInfo, including the curve identifier and public point. |
| Share | `Share` | Plaintext UTF-8 JSON using the version 1 share contract. |

Public-key exports use the `BEGIN PUBLIC KEY` and `END PUBLIC KEY` PEM markers.
Signature files contain only the DER signature; the document, public key, and
hash algorithm are supplied separately when verifying.

The `Share` dataclass and JSON fields, types, and validation rules are defined in
[Share representation](crypto.md#share-representation). Storage delegates share
encoding and decoding to `serialize_share()` and `deserialize_share()`.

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
Binary data and line endings are preserved unchanged.

**Errors:** Propagates file access errors such as `FileNotFoundError`,
`IsADirectoryError`, and `PermissionError`. Unsupported path types raise
`TypeError`.

**Security:** The complete file is loaded into memory without a size limit.
Signing and verification must use the exact bytes returned by this function.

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

**Returns:** The original signature bytes after validating DER encoding with
`decode_dss_signature()`. The signature is not re-encoded.

**Errors:** Raises `ValueError` for empty or malformed DER signatures.
Propagates filesystem errors such as `FileNotFoundError`, `IsADirectoryError`
and `PermissionError`. Unsupported path types raise `TypeError`.

**Security:** DER validation only checks the encoding. Pass the returned bytes
with the document bytes and a trusted public key to `verify()` to check signature
validity. The complete signature file is loaded into memory.

### `export_signature`

Exports a DER-encoded ECDSA signature to a new binary file.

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
Type and DER validation happen before the destination is created.

**Errors:** Raises `TypeError` for a non-bytes signature and `ValueError` for
malformed DER. Existing destinations raise `FileExistsError`; other filesystem
errors propagate. Unsupported path types raise `TypeError`.

**Security:** Export validates the DER encoding. Use `verify()` with the document
and trusted public key to check signature validity before exporting.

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

**Input constraints:** The file must contain a PEM-encoded EC public key on
P-256 (`secp256r1`), P-384 (`secp384r1`), or P-521 (`secp521r1`).

**Returns:** An ECDSA public key object usable with `verify()` and
`public_key_to_fingerprint()`. The curve and public coordinates are loaded from
the file; the caller does not supply a curve argument.

**Errors:** Raises `ValueError` for empty or malformed PEM, private-key PEM or
an unsupported curve. Raises `TypeError` for a loaded public key that is not
an EC key, or for an unsupported path type. Library `UnsupportedAlgorithm`
errors and filesystem errors such as `FileNotFoundError`, `IsADirectoryError`
and `PermissionError` propagate.

**Security:** Importing validates the key type and curve, but does not authenticate
the owner.

### `export_public_key`

Exports an ECDSA public key to a new PEM file.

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
must already exist. The argument must be an `ec.EllipticCurvePublicKey`.
Export does not apply the supported-curve restriction used by
`import_public_key()`.

**Returns:** `None`. Writes a PEM-encoded SubjectPublicKeyInfo public key,
including curve information, with the `BEGIN PUBLIC KEY` header. The private
scalar is not included. Type validation and serialization happen before the
destination is created. The file is created exclusively; existing paths,
including symbolic links, are rejected. If writing or closing fails, the
function attempts to remove the file it just created and propagates the
original error.

**Errors:** Raises `TypeError` when `public_key` is not an ECDSA public key,
including when a private key is supplied. Existing destinations raise
`FileExistsError`; other filesystem errors propagate. Unsupported path types
raise `TypeError`. Errors from the library's public-key serialization propagate.

**Security:** Public keys can be shared, but their origin must be trusted before
verification. Exporting a key does not authenticate its owner.

## Share functions

These functions read and write the
plaintext JSON representation documented in [crypto.md](crypto.md#share-representation).

### `read_share`

Reads one plaintext JSON share file and validates its contents.

```python
read_share(
    path: str | PathLike[str],
) -> Share
```

| Parameter | Type | Description |
| --- | --- | --- |
| `path` | `str` or `PathLike[str]` | Path to one share file, for example `share-1.json`. |

**Input constraints:** The file must contain one version 1 share JSON object
encoded as UTF-8, at most `MAX_SHARE_JSON_BYTES = 4096` bytes long. The share's
field must match the group order of P-256, P-384, or P-521.

**Returns:** A validated `Share` object returned by `deserialize_share()`.
The file is opened in binary mode and read up to 4097 bytes, allowing files
exceeding the 4096-byte limit to be rejected without loading them completely.

**Errors:** Raises `ValueError` for oversized files or contents rejected by
`deserialize_share()`, including invalid UTF-8, malformed JSON, unsupported
metadata, or out-of-range share values. Unsupported path types raise
`TypeError`. Filesystem errors such as `FileNotFoundError`, `IsADirectoryError`,
and `PermissionError` propagate.

**Security:** The file contains a plaintext share. Successful reading checks
its structure and values; the caller must check its key ID and field against a
trusted public key before using it for reconstruction.

### `export_share`

Validates and exports one share to a new plaintext JSON file.

```python
export_share(
    path: str | PathLike[str],
    share: Share,
) -> None
```

| Parameter | Type | Description |
| --- | --- | --- |
| `path` | `str` or `PathLike[str]` | Destination for one share, for example `share-1.json`. |
| `share` | `Share` | Share accepted by `serialize_share()`. |

**Input constraints:** The destination must not exist and its parent directory
must already exist. The share must satisfy the version 1 JSON contract,
including supported field, coordinate ranges, and the 4096-byte encoded limit.

**Returns:** `None`. Writes the bytes returned by `serialize_share()` unchanged.
Validation and serialization happen before the destination is created.
The file is created exclusively using `O_CREAT | O_EXCL`; an existing path,
including a symbolic link, is rejected. On POSIX, creation requests mode `0o600`
(owner read/write), subject to the process umask. If writing or closing fails,
the function attempts to remove the newly created file.

**Errors:** Propagates `TypeError` or `ValueError` from `serialize_share()` for
invalid share types, values, metadata, or encoded size. A key ID that cannot be
UTF-8 encoded raises `UnicodeEncodeError`, a subclass of `ValueError`.
Unsupported path types raise `TypeError`. Existing destinations raise
`FileExistsError`; other filesystem errors, including cleanup errors, propagate.

**Security:** File permissions restrict access on POSIX, but the file remains
plaintext. Password-based share encryption and integrity protection are not
implemented by this function.

## Tests

Run the repository's test suite from the repository root in the configured
virtual environment:

```sh
python3 -m pytest client/tests -q
```

The storage tests cover preserving document bytes, reloading signatures and
public keys for verification, and share-file round trips. They also check
invalid inputs, file access errors, and refusal to overwrite existing files.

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
- existing symbolic links rejected without changing their targets
- newly created public-key file removed after simulated write or close failures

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

### Share-file tests

- string and `Path` paths supported during export and reading
- exported bytes match `serialize_share()` and the reloaded share equals the original
- POSIX share-file permissions exclude access for group and others
- existing files and symbolic-link destinations rejected without changing them
- invalid shares rejected before file creation
- partial file removed after a simulated write failure
- empty, malformed, and oversized files rejected without changing their contents
- missing files and parent directories raise `FileNotFoundError`
- unsupported path types rejected during reading and export

### Key-generation demo tests

- new and existing directories accepted, with unrelated files preserved
- output collisions and repeated generation preserve existing files
- failed public-key and share exports clean up newly created outputs
- existing directories, including those created concurrently, retained on failure
- generated shares reconstruct a key that signs and verifies a document

## Integration limits

- Signature files contain only the detached DER signature. The document, trusted
  public key and ECDSA/SHA-256 algorithm contract are supplied separately.
- Importing a public key does not authenticate its source. The application must
  establish trust before using it for signature verification or share validation.
- Share files are plaintext. Password-based encryption and authenticated share
  storage remain to be integrated.
- Documents, signatures, and public-key files are loaded completely into memory
  without size limits. Share-file reads are bounded by the JSON size limit.
- Signature export does not remove partial files after write failures.
  Public-key and share exports attempt cleanup after output failures.
  Cleanup can fail, and removing a share file does not guarantee that plaintext
  bytes are erased from storage.
- There is no private-key import or export function. The demo persists the
  public key and individual shares, then reconstructs the private key for signing.
