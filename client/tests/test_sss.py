import pytest

from client.app.crypto.sss import (
    calculate_points,
    calculate_secret,
    division,
    evaluate_polynomial,
    generate_coefficients,
    generate_shares,
    inverse,
)


def test_inverse_returns_multiplicative_inverse():
    assert inverse(3, 7) == 5
    assert (3 * inverse(3, 7)) % 7 == 1


def test_inverse_of_zero_raises_value_error():
    with pytest.raises(ValueError, match="no multiplicative inverse"):
        inverse(0, 7)


def test_division_uses_modular_inverse():
    assert division(4, 3, 7) == 6


def test_generate_coefficients_keeps_secret_as_constant_term(monkeypatch):
    generated_values = iter([3, 7])
    monkeypatch.setattr(
        "client.app.crypto.sss.randbelow",
        lambda q: next(generated_values),
    )

    assert generate_coefficients(secret=5, degree=2, q=17) == [3, 7, 5]


def test_generate_coefficients_rejects_invalid_arguments():
    with pytest.raises(ValueError, match=r"Secret must be in the range \[0, q\)"):
        generate_coefficients(secret=17, degree=2, q=17)

    with pytest.raises(ValueError, match="Degree must be at least 1"):
        generate_coefficients(secret=5, degree=0, q=17)


def test_evaluate_polynomial_returns_value_modulo_q():
    assert evaluate_polynomial([3, 7, 5], x=2, q=17) == 14


def test_generate_shares_returns_unique_nonzero_x_values(monkeypatch):
    generated_values = iter([0, 2, 2, 4, 7])
    monkeypatch.setattr(
        "client.app.crypto.sss.randbelow",
        lambda q: next(generated_values),
    )

    assert generate_shares(number_of_shares=3, q=17) == [1, 3, 5]


def test_generate_shares_rejects_invalid_number_of_shares():
    with pytest.raises(ValueError, match="bigger than 0"):
        generate_shares(number_of_shares=0, q=17)

    with pytest.raises(ValueError, match="smaller than q"):
        generate_shares(number_of_shares=17, q=17)


def test_calculate_points_returns_x_and_y_pairs():
    assert calculate_points([1, 2, 3], [3, 7, 5], q=17) == [
        (1, 15),
        (2, 14),
        (3, 2),
    ]


def test_calculate_secret_reconstructs_constant_term():
    points = [(1, 15), (2, 14), (3, 2)]

    assert calculate_secret(points, q=17) == 5


def test_calculate_secret_reconstructs_secret_from_generated_points():
    coefficients = [8, 4, 12, 9]
    points = calculate_points([1, 2, 4, 5], coefficients, q=17)

    assert calculate_secret(points, q=17) == 9


def test_calculate_secret_rejects_empty_points():
    with pytest.raises(ValueError, match="At least one share is required"):
        calculate_secret([], q=17)


def test_calculate_secret_rejects_duplicate_x_coordinates():
    with pytest.raises(ValueError, match="distinct x coordinates"):
        calculate_secret([(1, 15), (1, 14), (3, 2)], q=17)

