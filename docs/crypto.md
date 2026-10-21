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

TODO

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

## Open decisions

- How to ensure that the public key is trusted?
- Share metadata - storing `k`, `n`, curve and key info in shares

## TODO

- Invalid share handling (share metadata?)
- A single SSS interface taking `secret`, `k`, `n` and returning shares + taking shares and returning secret
- `1 <= k <= n` validation

## Issues

- No app configuration for SSS prime field or curve
- No `1 <= k <= n` validation
- No `k = 1` support
- No `x`, `y` validation in `calculate_points()` and `calculate_secret()`
- No share number validation (if reconstruction requires `k`, supplying fewer than `k` shares should raise an error)
