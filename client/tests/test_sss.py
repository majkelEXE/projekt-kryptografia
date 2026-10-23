from dataclasses import replace

import pytest

from client.app.crypto.sss import (
    Share,
    _calculate_points,
    _division,
    _evaluate_polynomial,
    _generate_coefficients,
    _generate_x_coordinates,
    _inverse,
    reconstruct_secret,
    split_secret,
)


def test_inverse_returns_multiplicative_inverse():
    assert _inverse(3, 7) == 5
    assert (3 * _inverse(3, 7)) % 7 == 1


def test_inverse_of_zero_raises_value_error():
    with pytest.raises(ValueError, match="no multiplicative inverse"):
        _inverse(0, 7)


def test_division_uses_modular_inverse():
    assert _division(4, 3, 7) == 6


def test_generate_coefficients_keeps_secret_as_constant_term(monkeypatch):
    generated_values = iter([3, 7])
    monkeypatch.setattr(
        "client.app.crypto.sss.randbelow",
        lambda q: next(generated_values),
    )

    assert _generate_coefficients(secret=5, degree=2, q=17) == [3, 7, 5]


def test_generate_coefficients_rejects_invalid_arguments():
    with pytest.raises(ValueError, match=r"Secret must be in the range \[1, q\)"):
        _generate_coefficients(secret=0, degree=2, q=17)

    with pytest.raises(ValueError, match=r"Secret must be in the range \[1, q\)"):
        _generate_coefficients(secret=17, degree=2, q=17)

    with pytest.raises(ValueError, match="Degree must be nonnegative"):
        _generate_coefficients(secret=5, degree=-1, q=17)


def test_generate_coefficients_supports_constant_polynomial():
    assert _generate_coefficients(secret=5, degree=0, q=17) == [5]


def test_generate_coefficients_requires_nonzero_leading_coefficient(monkeypatch):
    generated_values = iter([0, 3, 7])
    monkeypatch.setattr(
        "client.app.crypto.sss.randbelow",
        lambda _: next(generated_values),
    )

    assert _generate_coefficients(secret=5, degree=2, q=17) == [3, 7, 5]


def test_evaluate_polynomial_returns_value_modulo_q():
    assert _evaluate_polynomial([3, 7, 5], x=2, q=17) == 14


def test_generate_x_coordinates_returns_unique_nonzero_x_values(monkeypatch):
    generated_values = iter([0, 2, 2, 4])
    monkeypatch.setattr(
        "client.app.crypto.sss.randbelow",
        lambda _: next(generated_values),
    )
    shares = _generate_x_coordinates(number_of_shares=3, q=17)

    assert len(shares) == 3
    assert len(set(shares)) == 3
    assert all(1 <= x < 17 for x in shares)
    assert set(shares) == {1, 3, 5}


def test_calculate_points_returns_x_and_y_pairs():
    assert _calculate_points([1, 2, 3], [3, 7, 5], q=17) == [
        (1, 15),
        (2, 14),
        (3, 2),
    ]


def test_calculate_points_rejects_invalid_coordinates():
    with pytest.raises(ValueError, match="field range"):
        _calculate_points([0], [5], q=17)

    with pytest.raises(ValueError, match="field range"):
        _calculate_points([17], [5], q=17)

    with pytest.raises(ValueError, match="distinct"):
        _calculate_points([1, 1], [5], q=17)


def test_calculate_points_rejects_invalid_coefficients():
    with pytest.raises(ValueError, match="Coefficients must not be empty"):
        _calculate_points([1], [], q=17)

    with pytest.raises(ValueError, match="field range"):
        _calculate_points([1], [17], q=17)


@pytest.mark.parametrize(
    ("arr_of_x", "coefficients", "q"),
    [
        (None, [5], 17),
        ([1], None, 17),
        (["1"], [5], 17),
        ([1], ["5"], 17),
    ],
)
def test_calculate_points_rejects_invalid_types(arr_of_x, coefficients, q):
    with pytest.raises(TypeError):
        _calculate_points(arr_of_x, coefficients, q)


def test_reconstruct_secret_reconstructs_constant_term():
    shares = [
        Share(x=1, y=15, threshold=3, field=17, key_id="key"),
        Share(x=2, y=14, threshold=3, field=17, key_id="key"),
        Share(x=3, y=2, threshold=3, field=17, key_id="key"),
    ]

    assert reconstruct_secret(shares) == 5


def test_reconstruct_secret_reconstructs_secret_from_generated_points():
    coefficients = [8, 4, 12, 9]
    shares = [
        Share(x=x, y=y, threshold=4, field=17, key_id="key")
        for x, y in _calculate_points([1, 2, 4, 5], coefficients, q=17)
    ]

    assert reconstruct_secret(shares) == 9


def test_reconstruct_secret_rejects_empty_shares():
    with pytest.raises(ValueError, match="At least one share is required"):
        reconstruct_secret([])


def test_reconstruct_secret_rejects_duplicate_x_coordinates():
    shares = [
        Share(x=1, y=15, threshold=3, field=17, key_id="key"),
        Share(x=1, y=14, threshold=3, field=17, key_id="key"),
        Share(x=3, y=2, threshold=3, field=17, key_id="key"),
    ]

    with pytest.raises(ValueError, match="distinct x coordinates"):
        reconstruct_secret(shares)


def test_reconstruct_secret_rejects_duplicate_shares():
    share = Share(x=1, y=15, threshold=1, field=17, key_id="key")

    with pytest.raises(ValueError, match="Shares must be unique"):
        reconstruct_secret([share, share])


def test_split_and_reconstruct_secret():
    shares = split_secret(
        secret=5,
        threshold=3,
        share_count=5,
        field=17,
        key_id="key",
    )

    assert len(shares) == 5
    assert reconstruct_secret(shares[:3]) == 5


def test_split_and_reconstruct_secret_supports_threshold_one():
    shares = split_secret(
        secret=5,
        threshold=1,
        share_count=3,
        field=17,
        key_id="key",
    )

    assert reconstruct_secret(shares[:1]) == 5


def test_reconstruct_secret_requires_threshold_shares():
    shares = split_secret(
        secret=5,
        threshold=3,
        share_count=5,
        field=17,
        key_id="key",
    )

    with pytest.raises(ValueError, match="At least threshold shares"):
        reconstruct_secret(shares[:2])


@pytest.mark.parametrize(
    ("function", "args"),
    [
        (_generate_x_coordinates, (0, 17)),
        (split_secret, (5, 0, 3, 17, "key")),
        (split_secret, (5, 4, 3, 17, "key")),
    ],
)
def test_secret_sharing_rejects_invalid_counts(function, args):
    with pytest.raises(ValueError):
        function(*args)


def test_split_secret_rejects_invalid_types():
    with pytest.raises(TypeError, match="Secret must be an integer"):
        split_secret("5", 3, 5, 17, "key")

    with pytest.raises(TypeError, match="Key ID must be a string"):
        split_secret(5, 3, 5, 17, 123)


def test_split_secret_rejects_invalid_field():
    with pytest.raises(ValueError, match="Field must be greater than 1"):
        split_secret(1, 1, 1, 1, "key")


def test_reconstruct_secret_rejects_incompatible_metadata():
    shares = split_secret(5, 3, 3, 17, "key")
    incompatible_share = Share(
        x=shares[2].x,
        y=shares[2].y,
        threshold=2,
        field=17,
        key_id="key",
    )

    with pytest.raises(ValueError, match="matching metadata"):
        reconstruct_secret([shares[0], shares[1], incompatible_share])


@pytest.mark.parametrize(
    "share",
    [
        Share(x=0, y=1, threshold=1, field=17, key_id="key"),
        Share(x=1, y=17, threshold=1, field=17, key_id="key"),
    ],
)
def test_reconstruct_secret_rejects_out_of_range_values(share):
    with pytest.raises(ValueError, match="field range"):
        reconstruct_secret([share])


@pytest.mark.parametrize("change", [{"field": 19}, {"key_id": "other-key"}])
def test_reconstruction_rejects_mixed_field_or_key(change):
    shares = [Share(1, 8, 2, 17, "key"), Share(2, 11, 2, 17, "key")]
    shares[1] = replace(shares[1], **change)
    with pytest.raises(ValueError, match="matching metadata"):
        reconstruct_secret(shares)


@pytest.mark.parametrize("shares", [None, (), [None], [(1, 2)]])
def test_reconstruction_rejects_invalid_input_types(shares):
    with pytest.raises(TypeError):
        reconstruct_secret(shares)
