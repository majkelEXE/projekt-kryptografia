"""Tests for ECDSA key generation."""

import pytest
from cryptography.hazmat.primitives.asymmetric import ec

from client.app.crypto.keys import generate_key_pair, private_key_to_value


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