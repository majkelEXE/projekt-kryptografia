"""Shamir Secret Sharing operations.

Public API: Share, split_secret, and reconstruct_secret.
"""

from dataclasses import dataclass
from secrets import randbelow


def _require_int(value: object, name: str) -> None:
    if type(value) is not int:
        raise TypeError(f"{name} must be an integer.")


def _validate_field(field: int) -> None:
    _require_int(field, "Field")
    if field <= 1:
        raise ValueError("Field must be greater than 1.")


@dataclass(frozen=True)
class Share:
    """A Shamir share and the metadata required to validate it."""
    x: int
    y: int
    threshold: int
    field: int
    key_id: str


# Field operations
def _inverse(a: int, q: int) -> int:
    _require_int(a, "Value")
    _validate_field(q)
    if a % q == 0:
        raise ValueError("Zero has no multiplicative inverse")
    return pow(a, -1, q)


def _division(a: int, b: int, q: int) -> int:
    return (a * _inverse(b, q)) % q


# Polynomial operations
def _generate_coefficients(secret: int, degree: int, q: int) -> list[int]:
    _require_int(secret, "Secret")
    _require_int(degree, "Degree")
    _validate_field(q)
    if not 1 <= secret < q:
        raise ValueError("Secret must be in the range [1, q).")
    if degree < 0:
        raise ValueError("Degree must be nonnegative.")

    random_coefficients: list[int] = []
    if degree:
        leading_coefficient = randbelow(q)
        while leading_coefficient == 0:
            leading_coefficient = randbelow(q)
        random_coefficients = [
            leading_coefficient,
            *(randbelow(q) for _ in range(degree - 1)),
        ]
    return [*random_coefficients, secret]


def _evaluate_polynomial(
    coefficients: list[int], x: int, q: int
) -> int:
    """Evaluate a polynomial using Horner's method."""
    _require_int(x, "X coordinate")
    _validate_field(q)
    result = 0
    for coefficient in coefficients:
        result = (result * x + coefficient) % q
    return result


# Shares
def _generate_x_coordinates(number_of_shares: int, q: int) -> list[int]:
    _require_int(number_of_shares, "Number of shares")
    _validate_field(q)
    if number_of_shares <= 0:
        raise ValueError("Number of shares must be bigger than 0.")
    if number_of_shares > q - 1:
        raise ValueError("Number of shares must be smaller than q.")

    x_values: set[int] = set()
    while len(x_values) < number_of_shares:
        x_values.add(randbelow(q - 1) + 1)
    return list(x_values)


def _calculate_points(
    arr_of_x: list[int], coefficients: list[int], q: int
) -> list[tuple[int, int]]:
    if not isinstance(arr_of_x, list):
        raise TypeError("X coordinates must be provided as a list.")
    if not isinstance(coefficients, list):
        raise TypeError("Coefficients must be provided as a list.")
    _validate_field(q)
    if not coefficients:
        raise ValueError("Coefficients must not be empty.")
    if any(type(x) is not int for x in arr_of_x):
        raise TypeError("X coordinates must be integers.")
    if any(type(coefficient) is not int for coefficient in coefficients):
        raise TypeError("Coefficients must be integers.")
    if any(not 1 <= x < q for x in arr_of_x):
        raise ValueError("X coordinates must be in the field range.")
    if any(not 0 <= coefficient < q for coefficient in coefficients):
        raise ValueError("Coefficients must be in the field range.")
    if len(set(arr_of_x)) != len(arr_of_x):
        raise ValueError("X coordinates must be distinct.")
    return [(x, _evaluate_polynomial(coefficients, x, q)) for x in arr_of_x]


def split_secret(
    secret: int,
    threshold: int,
    share_count: int,
    field: int,
    key_id: str,
) -> list[Share]:
    """Split a secret into Shamir shares."""
    _require_int(threshold, "Threshold")
    _require_int(share_count, "Share count")
    _validate_field(field)
    if threshold < 1 or threshold > share_count:
        raise ValueError("Threshold must be between 1 and share count.")
    if share_count >= field:
        raise ValueError("Share count must be smaller than field.")
    if share_count <= 0:
        raise ValueError("Number of shares must be bigger than 0.")
    if not isinstance(key_id, str):
        raise TypeError("Key ID must be a string.")
    if not key_id:
        raise ValueError("Key ID must not be empty.")

    coefficients = _generate_coefficients(secret, threshold - 1, field)
    x_values = _generate_x_coordinates(share_count, field)
    points = _calculate_points(x_values, coefficients, field)
    return [
        Share(x=x, y=y, threshold=threshold, field=field, key_id=key_id)
        for x, y in points
    ]


def reconstruct_secret(shares: list[Share]) -> int:
    """Reconstruct a secret from a sufficient set of compatible shares."""
    if not isinstance(shares, list):
        raise TypeError("Shares must be provided as a list.")
    if not shares:
        raise ValueError("At least one share is required.")
    if any(not isinstance(share, Share) for share in shares):
        raise TypeError("Shares must contain Share objects.")
    if len(set(shares)) != len(shares):
        raise ValueError("Shares must be unique.")

    first_share = shares[0]
    _require_int(first_share.threshold, "Threshold")
    _validate_field(first_share.field)
    if first_share.threshold < 1:
        raise ValueError("Threshold must be at least 1.")
    if not isinstance(first_share.key_id, str) or not first_share.key_id:
        raise ValueError("Key ID must not be empty.")
    for share in shares:
        _require_int(share.x, "X coordinate")
        _require_int(share.y, "Y value")
        _require_int(share.threshold, "Threshold")
        _validate_field(share.field)
        if not isinstance(share.key_id, str) or not share.key_id:
            raise ValueError("Key ID must not be empty.")
    if len(shares) < first_share.threshold:
        raise ValueError("At least threshold shares are required.")
    if any(
        share.threshold != first_share.threshold
        or share.field != first_share.field
        or share.key_id != first_share.key_id
        for share in shares
    ):
        raise ValueError("Shares must have matching metadata.")

    x_values = [share.x for share in shares]
    if any(not 1 <= x < first_share.field for x in x_values):
        raise ValueError("Share x coordinates must be in the field range.")
    if any(not 0 <= share.y < first_share.field for share in shares):
        raise ValueError("Share y values must be in the field range.")
    if len(set(x_values)) != len(x_values):
        raise ValueError("Shares must have distinct x coordinates.")

    points = [(share.x, share.y) for share in shares]
    secret = 0
    q = shares[0].field
    for index, (x_i, y_i) in enumerate(points):
        basis = y_i
        for other_index, (x_j, _) in enumerate(points):
            if index == other_index:
                continue
            basis = _division(basis * (0 - x_j), x_i - x_j, q)
        secret = (secret + basis) % q

    return secret
