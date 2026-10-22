"""
Variables used throughout this file:
    secret: The value that is hidden and later reconstructed.
    q: The size of the finite field and the modulus used for all operations.
    degree: The degree of the polynomial used to create the shares.
    coefficients: Polynomial coefficients, ordered from the highest power to the constant term.
    x: A non-zero field element identifying a share.
    y: The value of the polynomial at x.
    points: Shares represented as (x, y) pairs.
"""

from secrets import randbelow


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
    if degree < 1:
        raise ValueError("Degree must be at least 1.")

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
    if number_of_shares <= 0:
        raise ValueError("Number of shares must be bigger than 0.")
    if number_of_shares > q - 1:
        raise ValueError("Number of shares must be smaller than q.")

    x_values: set[int] = set()
    while len(x_values) < number_of_shares:
        x_values.add(randbelow(q - 1) + 1)
    return list(x_values)


def calculate_points(
    arr_of_x: list[int], coefficients: list[int], q: int
) -> list[tuple[int, int]]:
    return [(x, evaluate_polynomial(coefficients, x, q)) for x in arr_of_x]


# Secret reconstruction
def calculate_secret(points: list[tuple[int, int]], q: int) -> int:
    """Reconstruct and return the secret from the supplied shares."""
    if not points:
        raise ValueError("At least one share is required.")

    x_values = [x for x, _ in points]
    if len(set(x_values)) != len(x_values):
        raise ValueError("Shares must have distinct x coordinates.")

    secret = 0
    for index, (x_i, y_i) in enumerate(points):
        basis = y_i
        for other_index, (x_j, _) in enumerate(points):
            if index == other_index:
                continue
            basis = division(basis * (0 - x_j), x_i - x_j, q)
        secret = (secret + basis) % q

    return secret