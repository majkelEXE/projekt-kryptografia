"""Public contracts for key generation, scalar conversion, and identity."""

import pytest
from cryptography.hazmat.primitives.asymmetric import ec

from client.app.crypto.keys import (
    field_for_curve,
    generate_key_pair,
    int_to_private_key,
    private_key_to_value,
    public_key_to_fingerprint,
    validate_private_key,
)


def test_default_curves_are_p256():
    private_key, public_key = generate_key_pair()

    assert isinstance(private_key.curve, ec.SECP256R1)
    assert isinstance(public_key.curve, ec.SECP256R1)
    assert isinstance(int_to_private_key(67).curve, ec.SECP256R1)


@pytest.mark.parametrize("curve", [ec.SECP256R1(), ec.SECP384R1(), ec.SECP521R1()])
def test_generated_keys_use_requested_curve_and_form_a_pair(curve):
    private_key, public_key = generate_key_pair(curve)

    assert private_key.curve.name == curve.name
    assert public_key.public_numbers() == private_key.public_key().public_numbers()


def test_each_call_generates_a_new_key_pair():
    _, first_public = generate_key_pair()
    _, second_public = generate_key_pair()

    assert first_public.public_numbers() != second_public.public_numbers()


@pytest.mark.parametrize("curve", [ec.SECP256R1(), ec.SECP384R1(), ec.SECP521R1()])
def test_scalar_conversion_preserves_known_key(curve):
    original = ec.derive_private_key(67, curve)

    scalar = private_key_to_value(original)
    restored = int_to_private_key(scalar, curve)

    assert scalar == 67
    assert restored.public_key().public_numbers() == original.public_key().public_numbers()


@pytest.mark.parametrize(
    "operation",
    [
        pytest.param(generate_key_pair, id="generate"),
        pytest.param(lambda curve: int_to_private_key(67, curve), id="restore"),
        pytest.param(field_for_curve, id="field"),
    ],
)
@pytest.mark.parametrize(
    "curve,error",
    [(ec.SECP256K1(), ValueError), (None, TypeError), (ec.SECP256R1, TypeError)],
)
def test_curve_validation_at_each_entrypoint(operation, curve, error):
    with pytest.raises(error):
        operation(curve)


@pytest.mark.parametrize("curve", [ec.SECP256R1(), ec.SECP384R1(), ec.SECP521R1()])
@pytest.mark.parametrize("boundary", ["negative", "zero", "order"])
def test_scalar_boundaries_are_rejected(curve, boundary):
    scalar = {"negative": -1, "zero": 0, "order": curve.group_order}[boundary]

    with pytest.raises(ValueError):
        int_to_private_key(scalar, curve)


@pytest.mark.parametrize("scalar", [None, "67", 67.0, b"67"])
def test_noninteger_scalars_are_rejected(scalar):
    with pytest.raises(TypeError):
        int_to_private_key(scalar)


@pytest.mark.parametrize("curve", [ec.SECP256R1(), ec.SECP384R1(), ec.SECP521R1()])
def test_field_for_curve_returns_scalar_group_order(curve):
    assert field_for_curve(curve) == curve.group_order


@pytest.mark.parametrize(
    "curve,scalar,expected",
    [
        (ec.SECP256R1(), 1, "185fb9f153eb26cfe712c74463a3516eab46b67e2b1ea9ed207e19f19f8a8338"),
        (ec.SECP256R1(), 2, "19506be4f1ed1a63a714534de0045cda361355d75d07dcf591de03cd1c8867ce"),
        (ec.SECP384R1(), 1, "32f85c56458354038c2baf24a14c2e812a8194e61c71a156635f77b091d6fe6a"),
        (ec.SECP521R1(), 1, "e6ab95eaad42fe3dbd5d4f01d82bfb14b089154ca0c24b1040357b6e2d74f970"),
    ],
)
def test_fingerprint_matches_fixed_encoding_vectors(curve, scalar, expected):
    # Expected digests were checked with OpenSSL over curve.name + ":" + X9.62 point.
    public_key = ec.derive_private_key(scalar, curve).public_key()

    assert public_key_to_fingerprint(public_key) == expected


@pytest.mark.parametrize("use_private_key", [False, True])
def test_fingerprint_requires_public_key(key_pair, use_private_key):
    value = key_pair[0] if use_private_key else None

    with pytest.raises(TypeError):
        public_key_to_fingerprint(value)


@pytest.mark.parametrize("other_curve", [False, True])
def test_validation_rejects_unrelated_key(key_pair, other_curve):
    private_key, _ = key_pair
    curve = ec.SECP384R1() if other_curve else ec.SECP256R1()
    scalar = 67 if other_curve else 69
    unrelated = ec.derive_private_key(scalar, curve).public_key()

    with pytest.raises(ValueError):
        validate_private_key(private_key, unrelated)


@pytest.mark.parametrize("use_public_key", [False, True])
def test_private_key_to_value_requires_private_key(key_pair, use_public_key):
    value = key_pair[1] if use_public_key else 67

    with pytest.raises(TypeError):
        private_key_to_value(value)


@pytest.mark.parametrize("swap", ["private", "public"])
def test_validation_requires_ecdsa_key_types(key_pair, swap):
    private_key, public_key = key_pair
    arguments = (public_key, public_key) if swap == "private" else (private_key, private_key)

    with pytest.raises(TypeError):
        validate_private_key(*arguments)
