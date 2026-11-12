# Cryptographic module

## Scope

ECDSA key generation and validation, share serialization, document signing,
signature verification, SSS splitting and key reconstruction.

The signing workflow reconstructs the complete private key from SSS shares on
the server, then uses that key for ECDSA signing.

## Signature functions

### `sign`

Signs document bytes using ECDSA with SHA-256.

```python
sign(
    private_key: ec.EllipticCurvePrivateKey,
    document_bytes: bytes,
) -> bytes
```

| Parameter        | Type                         | Description                                          |
| ---------------- | ---------------------------- | ---------------------------------------------------- |
| `private_key`    | `ec.EllipticCurvePrivateKey` | Private key used to sign the document.               |
| `document_bytes` | `bytes`                      | Document content to sign. Empty bytes are supported. |

**Returns:** A DER-encoded ECDSA signature as bytes. The curve comes from the supplied key.

**Errors:** Raises `TypeError` when `private_key` is not an ECDSA private key or `document_bytes` is not `bytes`.

**Security:** The function hashes the document internally using SHA-256.

### `verify`

Verifies an ECDSA/SHA-256 signature against document bytes and a public key.

```python
verify(
    public_key: ec.EllipticCurvePublicKey,
    document_bytes: bytes,
    signature: bytes,
) -> bool
```

| Parameter        | Type                        | Description                                         |
| ---------------- | --------------------------- | --------------------------------------------------- |
| `public_key`     | `ec.EllipticCurvePublicKey` | Public key used to verify the signature.            |
| `document_bytes` | `bytes`                     | Document content whose signature is being verified. |
| `signature`      | `bytes`                     | DER-encoded ECDSA signature.                        |

**Returns:** `True` for a valid signature; `False` for an invalid or malformed signature, a changed document, or an unrelated public key.

**Errors:** Raises `TypeError` when `public_key` is not an ECDSA public key, or when `document_bytes` or `signature` is not `bytes`.

**Security:** Verification checks that the signature matches the document and
supplied public key.

## Key functions

### `generate_key_pair`

Generates a new ECDSA private key and its corresponding public key. Supports
P-256, P-384, and P-521.

```python
generate_key_pair(
    curve: ec.EllipticCurve = ec.SECP256R1(),
) -> tuple[ec.EllipticCurvePrivateKey, ec.EllipticCurvePublicKey]
```

| Parameter | Type               | Default          | Description                                   |
| --------- | ------------------ | ---------------- | --------------------------------------------- |
| `curve`   | `ec.EllipticCurve` | `ec.SECP256R1()` | Elliptic curve used to generate the key pair. |

**Returns:** A tuple containing the private key and public key.

**Errors:** Raises `TypeError` for a non-elliptic-curve argument and
`ValueError` for an unsupported curve.

**Security:** The returned private key must be kept secret.

### `private_key_to_value`

Extracts the private scalar as an integer for Shamir splitting.

```python
private_key_to_value(
    private_key: ec.EllipticCurvePrivateKey,
) -> int
```

| Parameter     | Type                         | Description                                 |
| ------------- | ---------------------------- | ------------------------------------------- |
| `private_key` | `ec.EllipticCurvePrivateKey` | Private key whose scalar will be extracted. |

**Returns:** The private scalar as an integer.

**Errors:** Raises `TypeError` when `private_key` is not an ECDSA private key.

**Security:** The integer contains the complete private key material, which cannot be exposed.

### `int_to_private_key`

Restores a private key from an integer scalar and the specified curve.

```python
int_to_private_key(
    private_value: int,
    curve: ec.EllipticCurve = ec.SECP256R1(),
) -> ec.EllipticCurvePrivateKey
```

| Parameter | Type | Default | Description |
| --- | --- | --- | --- |
| `private_value` | `int` | Required | Private scalar, for example one reconstructed from shares. |
| `curve` | `ec.EllipticCurve` | `ec.SECP256R1()` | Original key's elliptic curve. |

**Input constraints:** `private_value` must be an integer between 1 and the selected curve’s group order minus 1. The curve must be the same as the original key uses.

**Returns:** A private key object for the supplied scalar and curve.

**Errors:** Raises `TypeError` for a non-elliptic-curve argument and `ValueError`
for an unsupported curve. The underlying library raises `TypeError` for noninteger scalars and
`ValueError` for nonpositive scalars or values that produce an invalid key.
The function delegates scalar validation to the library rather than explicitly checking
the full scalar range.

**Security:** The restored key must be validated against a trusted public key.

### `field_for_curve`

Returns the SSS field modulus matching a supported ECDSA curve.

```python
field_for_curve(
    curve: ec.EllipticCurve,
) -> int
```

| Parameter | Type | Description |
| --- | --- | --- |
| `curve` | `ec.EllipticCurve` | Curve of the private key being split or reconstructed. |

**Returns:** The curve's prime group order, used as the SSS modulus. Every valid
private scalar for the curve is in `[1, field)`. Group order is not the
modulus of the elliptic curve's coordinate field.

**Errors:** Raises `TypeError` for a non-elliptic-curve argument and
`ValueError` for an unsupported curve.

### `public_key_to_fingerprint`

Creates the `key_id` used in SSS share metadata from an ECDSA public key.

```python
public_key_to_fingerprint(
    public_key: ec.EllipticCurvePublicKey,
) -> str
```

| Parameter    | Type                        | Description                                                |
| ------------ | --------------------------- | ---------------------------------------------------------- |
| `public_key` | `ec.EllipticCurvePublicKey` | Public key associated with the private scalar being split. |

**Returns:** A 64-character lowercase hexadecimal SHA-256 fingerprint computed
from `curve.name.encode("ascii") + b":" + public_key_bytes`, where
`public_key_bytes` is the uncompressed X9.62 point encoding. The curve name is
part of the fingerprint input.

**Errors:** Raises `TypeError` when `public_key` is not an ECDSA public key.

**Security:** The fingerprint identifies the public key without exposing the
private scalar.

### `validate_private_key`

Checks that a private key produces the expected public key, comparing the curve
and public coordinates.

```python
validate_private_key(
    private_key: ec.EllipticCurvePrivateKey,
    expected_public_key: ec.EllipticCurvePublicKey,
) -> None
```

| Parameter             | Type                         | Description                                                  |
| --------------------- | ---------------------------- | ------------------------------------------------------------ |
| `private_key`         | `ec.EllipticCurvePrivateKey` | Private key to validate after reconstruction.                |
| `expected_public_key` | `ec.EllipticCurvePublicKey`  | Trusted public key associated with the original signing key. |

**Returns:** `None`

**Errors:** Raises `TypeError` when `private_key` is not an ECDSA private key
or `expected_public_key` is not an ECDSA public key. Raises `ValueError` with the
message `Reconstructed key does not match the expected public key.` if the keys
differ.

### `validate_curve`

Checks that a curve is supported by the project.

```python
validate_curve(
    curve: ec.EllipticCurve,
) -> None
```

| Parameter | Type | Description |
| --- | --- | --- |
| `curve` | `ec.EllipticCurve` | Curve to check, for example the curve of an imported public key. |

**Returns:** `None` for P-256 (`secp256r1`), P-384 (`secp384r1`) and P-521 (`secp521r1`).

**Errors:** Raises `TypeError` for a non-elliptic-curve argument and
`ValueError` for an unsupported curve.


## Share representation

### Dataclass: `Share`

`common.crypto.sss.Share` is a frozen dataclass with the following fields:

```python
@dataclass(frozen=True)
class Share:
    x: int
    y: int
    threshold: int
    field: int
    key_id: str
```

| Field | Type | Description |
| --- | --- | --- |
| `x` | `int` | Nonzero share coordinate. Must satisfy `1 <= x < field`; coordinates must be distinct within a reconstruction. |
| `y` | `int` | Polynomial value at `x`, reduced modulo `field`. Must satisfy `0 <= y < field`; zero is allowed. |
| `threshold` | `int` | Minimum number of distinct shares required for reconstruction (`k`). |
| `field` | `int` | Prime modulus used for SSS arithmetic. For ECDSA keys, use `field_for_curve(original_curve)`. |
| `key_id` | `str` | Nonempty key identifier. The application uses `public_key_to_fingerprint(public_key)`. |

The object contains one polynomial point `(x, y)` and its reconstruction metadata.
Its fields cannot be reassigned. The constructor does not validate types or
values; validation occurs in the functions that consume shares.

The total share count (`n`), curve name, participant identity, and share-set
identifier are not stored in `Share`. The serialization layer derives the curve
name from `field`. In these modules a `key_id` identifies a signing key, not a
particular split of that key; the application relies on the server never
splitting a key twice (see [Integration limits](#integration-limits)). SSS and
serialization accept any nonempty string as `key_id`; they do not enforce the
fingerprint's length or hexadecimal syntax.

### Serialization: version 1 JSON

`common.crypto.serialization.serialize_share()` encodes one `Share` as a
UTF-8 JSON object. `deserialize_share()` restores it. The object must contain
exactly these eight fields:

| JSON field  | JSON type | Value or constraint                                                                           |
| ----------- | --------- | --------------------------------------------------------------------------------------------- |
| `format`    | string    | Exactly `"sss-share"`.                                                                        |
| `version`   | integer   | Exactly `1`; `true` and `1.0` are rejected.                                                   |
| `curve`     | string    | `"secp256r1"` (P-256), `"secp384r1"` (P-384), or `"secp521r1"` (P-521).                       |
| `x`         | string    | `Share.x` as canonical lowercase hexadecimal; `1 <= x < field`.                               |
| `y`         | string    | `Share.y` as canonical lowercase hexadecimal; `0 <= y < field`.                               |
| `threshold` | integer   | `Share.threshold`; `1 <= threshold < field`. Booleans and floating-point values are rejected. |
| `field`     | string    | `Share.field` as canonical lowercase hexadecimal; must equal the named curve's group order.   |
| `key_id`    | string    | `Share.key_id`, preserved unchanged; must be nonempty and encodable as UTF-8.                 |

`x`, `y`, and `field` are strings to preserve large integers in JSON consumers.
Their syntax is `0|[1-9a-f][0-9a-f]*`: no `0x` prefix, uppercase letters, signs,
whitespace, or leading zeros. Zero is encoded as `"0"`. Each hexadecimal string
is limited to 131 digits, the length of the largest supported group order;
the field and coordinate checks still enforce the selected curve's ranges.

The JSON input and output are limited to `MAX_SHARE_JSON_BYTES = 4096` bytes,
including whitespace. Missing, extra, or duplicate fields are rejected, as are
`NaN` and infinities. The serializer sorts object keys, omits optional whitespace,
and writes Unicode as UTF-8. The deserializer accepts other field orders,
whitespace, and valid JSON string escapes.

Example:
The following share

```python
from cryptography.hazmat.primitives.asymmetric import ec

from common.crypto.keys import field_for_curve
from common.crypto.sss import Share

share = Share(
    x=1,
    y=8,
    threshold=2,
    field=field_for_curve(ec.SECP256R1()),
    key_id="example-key",
)
```

has the following JSON representation, formatted here for readability:

```json
{
  "curve": "secp256r1",
  "field": "ffffffff00000000ffffffffffffffffbce6faada7179e84f3b9cac2fc632551",
  "format": "sss-share",
  "key_id": "example-key",
  "threshold": 2,
  "version": 1,
  "x": "1",
  "y": "8"
}
```

`"example-key"` illustrates an accepted identifier; application shares use the
public-key fingerprint instead.

**Security:** This JSON contains a plaintext share. Serialization provides no
encryption, integrity protection, or peer authentication. The current demo also
exports plaintext JSON files through `client.app.storage.shares`.

## SSS functions

Defined in `common.crypto.sss`.

### `split_secret`

Splits an integer secret into `share_count` Shamir shares.

```python
split_secret(
    secret: int,
    threshold: int,
    share_count: int,
    field: int,
    key_id: str,
) -> list[Share]
```

| Parameter | Type | Description |
| --- | --- | --- |
| `secret` | `int` | Secret to split; for ECDSA, the scalar returned by `private_key_to_value()`. |
| `threshold` | `int` | Required number of shares (`k`). |
| `share_count` | `int` | Total number of shares to generate (`n`). |
| `field` | `int` | Prime SSS modulus; use `field_for_curve()` for an ECDSA key. |
| `key_id` | `str` | Nonempty identifier shared by all generated shares. |

**Input constraints:** `1 <= secret < field` and
`1 <= threshold <= share_count < field`. Numeric arguments must be Python
integers; booleans are rejected. The caller must supply a prime `field`;
the implementation checks only its type and that it is greater than 1.

**Returns:** A list of `share_count` `Share` objects with distinct randomly
selected nonzero `x` coordinates and matching `threshold`, `field`, and `key_id`.
The polynomial degree is exactly `threshold - 1`, with a nonzero leading
coefficient when the degree is positive. A threshold of `1` uses a constant
polynomial, so each share contains the secret as its `y` value.

**Errors:** Raises `TypeError` for invalid argument types and `ValueError` for
invalid ranges or an empty key ID.

**Security:** Coefficients and coordinates use `secrets.randbelow()`. Keep the
secret and returned shares out of logs and unprotected persistent storage.

### `reconstruct_secret`

Reconstructs an integer secret by Lagrange interpolation at `x = 0`.

```python
reconstruct_secret(
    shares: list[Share],
) -> int
```

| Parameter | Type | Description |
| --- | --- | --- |
| `shares` | `list[Share]` | Shares used for reconstruction; tuples, generators, and non-`Share` elements are rejected. |

**Input constraints:** The list must be nonempty and contain at least
`threshold` shares with matching `threshold`, `field`, and nonempty `key_id`.
Numeric fields must be Python integers, excluding booleans; `threshold >= 1`
and `field > 1`. Each share must satisfy `1 <= x < field` and
`0 <= y < field`. Complete duplicates and repeated `x` coordinates are rejected.
As with splitting, primality is the caller's responsibility.

**Returns:** An integer in `[0, field)`, calculated using every supplied share.
For compatible, unmodified shares from `split_secret()`, this is the original
secret. The function neither restores an ECDSA object nor validates the scalar
against an expected public key.

**Errors:** Raises `TypeError` for a non-list argument, non-`Share` elements,
or invalid numeric types. Raises `ValueError` for an empty list, insufficient
shares, incompatible metadata, invalid ranges, duplicate shares or coordinates,
or an empty or non-string key ID. Invalid dataclass fields that cannot be hashed
can also raise `TypeError` during duplicate detection.

**Security:** Metadata checks do not prove that a share is honest or that all
shares came from the same split. Before signing, compare the shares' key IDs and
fields with a trusted public key, restore the scalar with `int_to_private_key()`
using that key's curve, and call `validate_private_key()`.

## Share serialization functions

Defined in `common.crypto.serialization`. Both functions use the version 1
JSON contract above. Unlike the general SSS functions, they accept only fields
matching the supported ECDSA curves' group orders.

### `serialize_share`

Validates a `Share` and encodes it as plaintext UTF-8 JSON bytes.

```python
serialize_share(
    share: Share,
) -> bytes
```

| Parameter | Type | Description |
| --- | --- | --- |
| `share` | `Share` | Share with values satisfying the version 1 JSON constraints. |

**Returns:** Compact JSON bytes containing exactly the eight version 1 fields.
The curve name is derived from `share.field`; the input object is not modified.

**Errors:** Raises `TypeError` for a non-`Share` input, invalid numeric types
(including booleans), or a non-string key ID. Raises `ValueError` for unsupported
fields, out-of-range values, an empty key ID, or output exceeding 4096 bytes.
A key ID that cannot be UTF-8 encoded raises `UnicodeEncodeError`, a subclass of
`ValueError`.

**Security:** The returned bytes contain the share in plaintext. This function
does not check the key ID against a public key or authenticate the share.

### `deserialize_share`

Validates plaintext UTF-8 JSON bytes and restores one `Share` object.

```python
deserialize_share(
    data: bytes,
) -> Share
```

| Parameter | Type | Description |
| --- | --- | --- |
| `data` | `bytes` | One UTF-8 JSON object satisfying the version 1 contract, at most 4096 bytes long. |

**Returns:** A `Share` with `x`, `y`, and `field` converted back to Python
integers. The envelope fields `format`, `version`, and `curve` are validated
but are not stored in the returned object.

**Errors:** Raises `TypeError` when `data` is not `bytes`, including `str` and
`bytearray`. Raises `ValueError` for invalid UTF-8 or JSON, excessive size or
nesting, missing, extra, or duplicate fields, unsupported format, version, or
curve, invalid hexadecimal values, invalid share values or metadata, or a
field that does not match the named curve.

**Security:** Successful decoding establishes structural validity, not the
share's origin, integrity, or association with a trusted public key.

## Tests

Run the suite from the repository root in the configured virtual environment:

```sh
python3 -m pytest common/tests client/tests/test_signing_workflow.py -q
```

| Test module | Contract covered |
| --- | --- |
| [test_keys.py](../common/tests/test_keys.py) | Supported curves, key-pair generation, scalar conversion, invalid scalar types, scalar boundaries on all supported curves, curve group orders, fixed fingerprint vectors, rejection of unrelated keys, and key-type checks in conversion and validation. |
| [test_sss.py](../common/tests/test_sss.py) | Public splitting and reconstruction APIs, independent polynomial vectors, every sufficient subset of small share sets, thresholds from 1 to n, and malformed or incompatible shares. |
| [test_signatures.py](../common/tests/test_signatures.py) | ECDSA/SHA-256 interoperability in both directions, empty and binary documents, tampering, unrelated keys, malformed DER, and invalid API argument roles. |
| [test_serialization.py](../common/tests/test_serialization.py) | Version 1 JSON schema, large integers on all supported curves, canonical hexadecimal values, metadata validation, duplicate fields, Unicode, and the exact size boundary. |
| [test_signing_workflow.py](../client/tests/test_signing_workflow.py) | Binary document reading, serialized-share reconstruction, public-key validation, signing, verification, and changed-document rejection at the minimum and maximum valid scalars on P-256, P-384, and P-521. |


## Integration limits

- Public keys used to identify shares, validate reconstruction, and verify
  signatures must come from a trusted application source. These helpers do not
  establish that trust.
- The share format has no share-set identifier. The server generates a new
  key for every group and never splits the same key twice, so `key_id`
  identifies both the key and its share set. Callers must keep this
  invariant; reconstruction cannot distinguish two splits of the same key.
- Serialization and the current demo's share-file storage use plaintext.
  Authenticated share encryption and password-based file protection remain
  to be integrated. Shares travel between the client and the server only
  over TLS.
- Callers control the lifetime of private keys, scalars, and share objects.
  Releasing Python references does not guarantee that their memory is erased.
