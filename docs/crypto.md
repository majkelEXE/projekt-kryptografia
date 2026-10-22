# Cryptographic module

## Scope

ECDSA key generation, private-scalar conversion, Shamir splitting,
reconstruction, and validation against the expected public key.

The complete private key is reconstructed before signing.

## Current implementation

- default curve: P-256
- private key passed to SSS as an integer
- SSS shares represented as `(x, y)` pairs
- private key validation against the expected public key

## Key functions

### `generate_key_pair`

Generates a new ECDSA private key and its corresponding public key.

```python
generate_key_pair(
    curve: ec.EllipticCurve = ec.SECP256R1(),
) -> tuple[ec.EllipticCurvePrivateKey, ec.EllipticCurvePublicKey]
```

| Parameter | Type | Default | Description |
| --- | --- | --- | --- |
| `curve` | `ec.EllipticCurve` | `ec.SECP256R1()` | Elliptic curve used to generate the key pair. |

**Returns:** A tuple containing the private key and public key, in that order.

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

**Input constraints:** `private_value` must be an integer between 1 and the selected curve’s group order minus 1. Use the same curve as the original key.

**Returns:** A private key object for the supplied scalar and curve.

**Errors:** The underlying library raises `TypeError` for noninteger scalars and
`ValueError` for nonpositive scalars or values that produce an invalid key.
The function delegates validation to the library rather than explicitly checking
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

### Key generation, conversion, and validation tests

They cover:

- P-256 as the default curve.
- Key generation using P-256, P-384, and P-521
- Correspondence between generated private and public keys.
- Distinct key pairs across each generation.
- Conversion of private keys to integer scalars.
- Restoration of private keys from integers.
- Rejection of invalid scalar values and types.
- Acceptance of reconstructed keys matching the expected public key.
- Rejection of unrelated keys and mismatched curves.

## Open discussion

- The public key used to create and validate shares must come from a trusted
  application source; the trust mechanism is outside the cryptographic helper.
- `field_for_curve()` centralizes the SSS field selection for supported ECDSA
  curves. The caller must use the same curve when restoring the private key.
- Share metadata currently stores `threshold`, `field`, and a public-key
  fingerprint as `key_id`, together with the share point coordinates `x` and
  `y`. The total share count and curve are supplied by the surrounding
  application rather than stored in each share.

## TODO

## Issues

- The application still needs to pass `field_for_curve(curve)` into
  `split_secret()` and retain the curve used for reconstruction.

  Example of the current application-level flow:

  ```python
  curve = ec.SECP256R1()
  private_key, public_key = generate_key_pair(curve)

  shares = split_secret(
      secret=private_key_to_value(private_key),
      threshold=2,
      share_count=3,
      field=field_for_curve(curve),
      key_id=public_key_to_fingerprint(public_key),
  )

  reconstructed_secret = reconstruct_secret(shares[:2])
  restored_key = int_to_private_key(reconstructed_secret, curve=curve)
  validate_private_key(restored_key, public_key)
  ```
