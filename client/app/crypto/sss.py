"""Shamir Secret Sharing operations."""

from dataclasses import dataclass
from secrets import randbelow


@dataclass(frozen=True)
class Share:
    """A Shamir share and the metadata required to validate it."""
    x: int
    y: int
    threshold: int
    field: int
    key_id: str


# Field operations
def inverse(a: int, q: int) -> int:
    if a % q == 0:
        raise ValueError("Zero has no multiplicative inverse")
    return pow(a, -1, q)


def division(a: int, b: int, q: int) -> int:
    return (a * inverse(b, q)) % q


# Polynomial operations
def generate_coefficients(secret: int, degree: int, q: int) -> list[int]:
    if not 0 <= secret < q:
        raise ValueError("Secret must be in the range [0, q).")
    if degree < 0:
        raise ValueError("Degree must be nonnegative.")

    random_coefficients = [randbelow(q) for _ in range(degree)]
    return [*random_coefficients, secret]


def evaluate_polynomial(
    coefficients: list[int], x: int, q: int
) -> int:
    """Evaluate a polynomial using Horner's method."""
    result = 0
    for coefficient in coefficients:
        result = (result * x + coefficient) % q
    return result


# Shares
def generate_shares(number_of_shares: int, q: int) -> list[int]:
    x_values: set[int] = set()
    while len(x_values) < number_of_shares:
        x_values.add(randbelow(q - 1) + 1)
    return list(x_values)


def calculate_points(
    arr_of_x: list[int], coefficients: list[int], q: int
) -> list[tuple[int, int]]:
    return [(x, evaluate_polynomial(coefficients, x, q)) for x in arr_of_x]


def split_secret(
    secret: int,
    threshold: int,
    share_count: int,
    field: int,
    key_id: str,
) -> list[Share]:
    """Split a secret into Shamir shares."""
    if threshold < 1 or threshold > share_count:
        raise ValueError("Threshold must be between 1 and share count.")
    if share_count >= field:
        raise ValueError("Share count must be smaller than field.")
    if share_count <= 0:
        raise ValueError("Number of shares must be bigger than 0.")
    if not key_id:
        raise ValueError("Key ID must not be empty.")

    coefficients = generate_coefficients(secret, threshold - 1, field)
    x_values = generate_shares(share_count, field)
    points = calculate_points(x_values, coefficients, field)
    return [
        Share(x=x, y=y, threshold=threshold, field=field, key_id=key_id)
        for x, y in points
    ]


def reconstruct_secret(shares: list[Share]) -> int:
    """Reconstruct a secret from a sufficient set of compatible shares."""
    if not shares:
        raise ValueError("At least one share is required.")

    first_share = shares[0]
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
            basis = division(basis * (0 - x_j), x_i - x_j, q)
        secret = (secret + basis) % q

    return secret