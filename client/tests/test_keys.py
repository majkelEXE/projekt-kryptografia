"""Tests for ECDSA key generation, scalar conversion, and key validation."""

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


def test_default_curve_is_p256():
    private_key, public_key = generate_key_pair()

    assert isinstance(private_key.curve, ec.SECP256R1)
    assert isinstance(public_key.curve, ec.SECP256R1)


@pytest.mark.parametrize("curve", [ec.SECP256R1(), ec.SECP384R1(), ec.SECP521R1()])
def test_generated_keys_use_requested_curve_and_form_a_pair(curve):
    private_key, public_key = generate_key_pair(curve)

    assert private_key.curve.name == curve.name
    assert public_key.curve.name == curve.name
    assert public_key.public_numbers() == private_key.public_key().public_numbers()


@pytest.mark.parametrize("curve", [ec.BrainpoolP256R1(), ec.SECP256K1()])
def test_generate_key_pair_rejects_unsupported_curve(curve):
    with pytest.raises(ValueError, match="Unsupported elliptic curve"):
        generate_key_pair(curve)


@pytest.mark.parametrize("curve", [None, "secp256r1", 256, ec.SECP256R1])
def test_generate_key_pair_rejects_invalid_types(curve):
    with pytest.raises(TypeError, match="elliptic curve"):
        generate_key_pair(curve)


def test_each_call_generates_a_new_key_pair():
    first_private, first_public = generate_key_pair()
    second_private, second_public = generate_key_pair()

    assert first_private.private_numbers() != second_private.private_numbers()
    assert first_public.public_numbers() != second_public.public_numbers()


def test_private_key_to_value_returns_private_value():
    private_key, _ = generate_key_pair()

    assert private_key_to_value(private_key) == (
        private_key.private_numbers().private_value
    )


@pytest.mark.parametrize("curve", [ec.SECP256R1(), ec.SECP384R1(), ec.SECP521R1()])
def test_private_key_to_value_returns_known_scalar(curve):
    private_key = ec.derive_private_key(67, curve)

    assert private_key_to_value(private_key) == 67


@pytest.mark.parametrize("curve", [ec.SECP256R1(), ec.SECP384R1(), ec.SECP521R1()])
def test_field_for_curve_returns_matching_group_order(curve):
    assert field_for_curve(curve) == curve.group_order


def test_field_for_curve_rejects_unsupported_curve():
    with pytest.raises(ValueError, match="Unsupported elliptic curve"):
        field_for_curve(ec.BrainpoolP256R1())


@pytest.mark.parametrize("curve", [None, "secp256r1", 256])
def test_field_for_curve_rejects_invalid_types(curve):
    with pytest.raises(TypeError, match="elliptic curve"):
        field_for_curve(curve)


@pytest.mark.parametrize("curve", [ec.SECP256R1(), ec.SECP384R1(), ec.SECP521R1()])
def test_public_key_to_fingerprint_is_stable_for_same_key(curve):
    private_key = ec.derive_private_key(67, curve)
    public_key = private_key.public_key()

    fingerprint = public_key_to_fingerprint(public_key)

    assert fingerprint == public_key_to_fingerprint(public_key)
    assert len(fingerprint) == 64
    assert fingerprint == fingerprint.lower()


def test_public_key_to_fingerprint_distinguishes_keys():
    first_public_key = ec.derive_private_key(67, ec.SECP256R1()).public_key()
    second_public_key = ec.derive_private_key(69, ec.SECP256R1()).public_key()

    assert public_key_to_fingerprint(first_public_key) != public_key_to_fingerprint(
        second_public_key
    )


def test_public_key_to_fingerprint_includes_curve_identity():
    p256_public_key = ec.derive_private_key(67, ec.SECP256R1()).public_key()
    p384_public_key = ec.derive_private_key(67, ec.SECP384R1()).public_key()

    assert public_key_to_fingerprint(p256_public_key) != public_key_to_fingerprint(
        p384_public_key
    )


@pytest.mark.parametrize("public_key", [None, "public key", 67])
def test_public_key_to_fingerprint_rejects_invalid_types(public_key):
    with pytest.raises(TypeError, match="ECDSA public key"):
        public_key_to_fingerprint(public_key)


def test_int_to_private_key_defaults_to_p256():
    private_key = int_to_private_key(67)

    assert isinstance(private_key.curve, ec.SECP256R1)
    assert private_key_to_value(private_key) == 67


@pytest.mark.parametrize("curve", [ec.SECP256R1(), ec.SECP384R1(), ec.SECP521R1()])
def test_private_key_integer_round_trip_preserves_key_pair(curve):
    private_key, public_key = generate_key_pair(curve)

    restored_key = int_to_private_key(private_key_to_value(private_key), curve)

    assert restored_key.curve.name == curve.name
    assert restored_key.private_numbers() == private_key.private_numbers()
    assert restored_key.public_key().public_numbers() == public_key.public_numbers()


@pytest.mark.parametrize("curve", [ec.BrainpoolP256R1(), ec.SECP256K1()])
def test_int_to_private_key_rejects_unsupported_curve(curve):
    with pytest.raises(ValueError, match="Unsupported elliptic curve"):
        int_to_private_key(67, curve)


@pytest.mark.parametrize("curve", [None, "secp256r1", 256, ec.SECP256R1])
def test_int_to_private_key_rejects_invalid_curve_types(curve):
    with pytest.raises(TypeError, match="elliptic curve"):
        int_to_private_key(67, curve)


@pytest.mark.parametrize("private_value", [0, -1])
def test_int_to_private_key_rejects_nonpositive_scalars(private_value):
    with pytest.raises(ValueError):
        int_to_private_key(private_value)


@pytest.mark.parametrize("private_value", [None, "67", 67.0, b"67"])
def test_int_to_private_key_rejects_noninteger_scalars(private_value):
    with pytest.raises(TypeError):
        int_to_private_key(private_value)


def test_int_to_private_key_rejects_p256_group_order():
    # The group order is public curve metadata; valid scalars are 1..order-1.
    order = int("FFFFFFFF00000000FFFFFFFFFFFFFFFFBCE6FAADA7179E84F3B9CAC2FC632551", 16)

    with pytest.raises(ValueError):
        int_to_private_key(order)


@pytest.mark.parametrize("curve", [ec.SECP256R1(), ec.SECP384R1(), ec.SECP521R1()])
def test_validate_private_key_accepts_reconstructed_matching_key(curve):
    original_key, expected_public_key = generate_key_pair(curve)
    restored_key = int_to_private_key(private_key_to_value(original_key), curve)

    validate_private_key(restored_key, expected_public_key)


def test_validate_private_key_rejects_unrelated_key():
    private_key = ec.derive_private_key(67, ec.SECP256R1())
    unrelated_key = ec.derive_private_key(69, ec.SECP256R1())

    with pytest.raises(ValueError, match="does not match the expected public key"):
        validate_private_key(private_key, unrelated_key.public_key())


def test_validate_private_key_rejects_same_scalar_on_different_curve():
    private_key = int_to_private_key(67, ec.SECP256R1())
    other_curve_key = int_to_private_key(67, ec.SECP384R1())

    with pytest.raises(ValueError, match="does not match the expected public key"):
        validate_private_key(private_key, other_curve_key.public_key())
