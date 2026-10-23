# Cryptographic module

## Scope

ECDSA key generation, private-scalar conversion, Shamir splitting,
reconstruction, validation against the expected public key, signing and
verification of raw documents.


## Current implementation

- default curve: P-256
- supported curves: P-256, P-384, P-521
- SSS modulus tied to the curve
- private key passed to SSS as an integer
- reconstructing shares gets all the metadata from the first share
- SSS shares represented as `(x, y)` pairs with metadata (threshold, field, key_id)
- private key validation against the expected public key
- ECDSA/SHA-256 signing and verification with DER-encoded signatures

## Key functions

### `sign`

Signs document bytes using ECDSA with SHA-256.

```python
sign(
    private_key: ec.EllipticCurvePrivateKey,
    document_bytes: bytes,
) -> bytes
```

| Parameter | Type | Description |
| --- | --- | --- |
| `private_key` | `ec.EllipticCurvePrivateKey` | Private key used to sign the document. |
| `document_bytes` | `bytes` | Exact document content to sign. Empty bytes are supported. |

**Returns:** A DER-encoded ECDSA signature as bytes. The curve comes from the supplied key.

**Errors:** Raises `TypeError` when `private_key` is not an ECDSA private key or `document_bytes` is not `bytes`.

**Security:** The function hashes the document internally; pass the original bytes rather than a precomputed digest. Validate a reconstructed private key against the trusted expected public key before signing.

### `verify`

Verifies an ECDSA/SHA-256 signature against document bytes and a public key.

```python
verify(
    public_key: ec.EllipticCurvePublicKey,
    document_bytes: bytes,
    signature: bytes,
) -> bool
```

| Parameter | Type | Description |
| --- | --- | --- |
| `public_key` | `ec.EllipticCurvePublicKey` | Public key used to verify the signature. |
| `document_bytes` | `bytes` | Exact document content whose signature is being verified. |
| `signature` | `bytes` | DER-encoded ECDSA signature. |

**Returns:** `True` for a valid signature; `False` for an invalid or malformed signature, a changed document, or an unrelated public key.

**Errors:** Raises `TypeError` when `public_key` is not an ECDSA public key, or `document_bytes` or `signature` is not `bytes`.

**Security:** Use a trusted public key and the exact original document bytes. The signature does not contain the public key or application metadata.

### `generate_key_pair`

Generates a new ECDSA private key and its corresponding public key. Supports
P-256, P-384, and P-521, matching the curves supported by `field_for_curve`.

```python
generate_key_pair(
    curve: ec.EllipticCurve = ec.SECP256R1(),
) -> tuple[ec.EllipticCurvePrivateKey, ec.EllipticCurvePublicKey]
```

| Parameter | Type | Default | Description |
| --- | --- | --- | --- |
| `curve` | `ec.EllipticCurve` | `ec.SECP256R1()` | Elliptic curve used to generate the key pair. |

**Returns:** A tuple containing the private key and public key, in that order.

**Errors:** Raises `TypeError` for a non-elliptic-curve argument and
`ValueError` for an unsupported curve.

**Security:** The private key cannot be exposed.

### `private_key_to_value`

Extracts the private scalar as an integer for Shamir splitting.

```python
private_key_to_value(
    private_key: ec.EllipticCurvePrivateKey,
) -> int
```

| Parameter | Type | Description |
| --- | --- | --- |
| `private_key` | `ec.EllipticCurvePrivateKey` | Private key whose scalar will be extracted. |

**Returns:** The private scalar as an integer. The integer does not encode the curve.

**Security:** The integer is secret thus cannot be exposed. The SSS field must represent it without truncation.

### `field_for_curve`

Returns the SSS field modulus matching a supported ECDSA curve.

```python
field_for_curve(
    curve: ec.EllipticCurve,
) -> int
```

The helper currently supports P-256, P-384, and P-521. It returns the
corresponding curve group order, which is a prime modulus large enough to
represent every valid private scalar for that curve.

**Errors:** Raises `TypeError` for a non-elliptic-curve argument and
`ValueError` for an unsupported curve.

### `public_key_to_fingerprint`

Creates the `key_id` used in SSS share metadata from an ECDSA public key.

```python
public_key_to_fingerprint(
    public_key: ec.EllipticCurvePublicKey,
) -> str
```

| Parameter | Type | Description |
| --- | --- | --- |
| `public_key` | `ec.EllipticCurvePublicKey` | Public key associated with the private scalar being split. |

**Returns:** A lowercase hexadecimal SHA-256 fingerprint of the public key's
curve name and canonical uncompressed X9.62 point representation. Including the
curve name prevents the same point encoding on different curves from sharing a
`key_id`.

**Errors:** Raises `TypeError` when `public_key` is not an ECDSA public key.

**Security:** The fingerprint identifies the public key without exposing the
private scalar. Use a trusted public key when creating and validating share
metadata.

### `int_to_private_key`

Restores a private key from an integer scalar and the specified curve. Supports
P-256, P-384, and P-521, matching `generate_key_pair` and `field_for_curve`.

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

**Input constraints:** `private_value` must be an integer between 1 and the selected curve’s group order minus 1. Use the same curve as the original key.

**Returns:** A private key object for the supplied scalar and curve.

**Errors:** Raises `TypeError` for a non-elliptic-curve argument and `ValueError`
for an unsupported curve. The underlying library raises `TypeError` for noninteger scalars and
`ValueError` for nonpositive scalars or values that produce an invalid key.
The function delegates scalar validation to the library rather than explicitly checking
the full scalar range.

**Security:** Conversion alone does not establish that reconstruction was correct.
Validate the restored key against the expected public key before signing.

### `validate_private_key`

Checks that a private key produces the expected public key, comparing the curve
and public coordinates.

```python
validate_private_key(
    private_key: ec.EllipticCurvePrivateKey,
    expected_public_key: ec.EllipticCurvePublicKey,
) -> None
```

| Parameter | Type | Description |
| --- | --- | --- |
| `private_key` | `ec.EllipticCurvePrivateKey` | Private key to validate after reconstruction. |
| `expected_public_key` | `ec.EllipticCurvePublicKey` | Trusted public key associated with the original signing key. |

**Returns:** `None`

**Errors:** Raises `ValueError` with the message
`Reconstructed key does not match the expected public key.` if the keys differ.

**Security:** The expected public key must come from a trusted source. A mismatch
detects an incorrect reconstruction but does not identify what went wrong.

## SSS functions

### `Share`

Each share is represented by an immutable `Share` object containing:

| Field | Description |
| --- | --- |
| `x` | Non-zero coordinate identifying the share. |
| `y` | Polynomial value at `x`. |
| `threshold` | Minimum number of shares required for reconstruction. |
| `field` | Finite-field modulus used for all calculations. |
| `key_id` | Identifier of the associated public-key fingerprint. |

The total number of generated shares is an input to splitting and is not
stored in each share.

### `split_secret`

Splits a secret into shares:

```python
split_secret(
    secret: int,
    threshold: int,
    share_count: int,
    field: int,
    key_id: str,
) -> list[Share]
```

The polynomial degree is `threshold - 1`. A threshold of `1` is supported
using a constant polynomial.

### `reconstruct_secret`

Reconstructs a secret from compatible shares:

```python
reconstruct_secret(shares: list[Share]) -> int
```

The function:

- requires at least `threshold` shares;
- rejects shares with different thresholds, fields, or key identifiers;
- rejects invalid coordinates and values outside the field range;
- rejects duplicate complete shares;
- rejects repeated `x` coordinates.

Invalid argument types raise `TypeError`. Values with valid types but invalid
ranges or incompatible metadata raise `ValueError`. In particular:

- splitting rejects invalid thresholds, share counts, fields, secrets, and
  empty key IDs; secrets must be in the range `[1, field)`;
- reconstruction rejects fewer than `threshold` shares and non-`Share` inputs;
- nonconstant polynomials use a nonzero leading coefficient;

## Tests

The signing workflow tests cover reading binary document bytes, reconstruction
from every sufficient subset of five shares, public-key validation, signing,
and verification on P-256, P-384, and P-521. They exercise minimum and maximum
valid private scalars and reject below-threshold subsets. Signature tests also
check library interoperability, document/signature tampering, unrelated keys,
malformed DER, and signatures made with the wrong hash algorithm.


## Open discussion

- The public key used to create and validate shares must come from a trusted
  application source; the trust mechanism is outside the cryptographic helper.
- `field_for_curve()` centralizes the SSS field selection for supported ECDSA
  curves. The caller must use the same curve when restoring the private key.
- Share metadata currently stores `threshold`, `field`, and a public-key
  fingerprint as `key_id`, together with the share point coordinates `x` and
  `y`. The total share count and curve are supplied by the surrounding
  application rather than stored in each share.


## Issues
