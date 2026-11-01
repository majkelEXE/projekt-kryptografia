"""SSS correctness and validation through its public API."""

from dataclasses import replace
from itertools import combinations

import pytest

from client.app.crypto.sss import Share, reconstruct_secret, split_secret


@pytest.mark.parametrize("secret", [1, 16])
@pytest.mark.parametrize("threshold", [1, 2, 3, 5])
def test_all_sufficient_subsets_recover_secret(secret, threshold):
    shares = split_secret(secret, threshold, 5, 17, "key")

    assert len(shares) == 5
    assert len({share.x for share in shares}) == 5
    assert all(1 <= share.x < 17 and 0 <= share.y < 17 for share in shares)
    assert all(
        (share.threshold, share.field, share.key_id) == (threshold, 17, "key")
        for share in shares
    )
    if threshold == 1:
        assert all(share.y == secret for share in shares)
    for count in range(threshold, 6):
        for subset in combinations(shares, count):
            assert reconstruct_secret(list(reversed(subset))) == secret


def test_linear_split_handles_zero_draws_and_coordinate_collisions(monkeypatch):
    draws = iter([0, 3, 0, 0, 1, 2])
    monkeypatch.setattr("client.app.crypto.sss.randbelow", lambda bound: next(draws))

    shares = split_secret(5, 2, 3, 17, "key")

    assert len({share.x for share in shares}) == 3
    assert all(1 <= share.x < 17 for share in shares)
    assert all(share.y != 5 for share in shares)
    for pair in combinations(shares, 2):
        assert reconstruct_secret(list(pair)) == 5


@pytest.mark.parametrize(
    "points,threshold",
    [
        ([(1, 15), (2, 14), (3, 2)], 3),  # 3*x**2 + 7*x + 5 modulo 17
        ([(1, 0), (2, 12)], 2),  # 12*x + 5 modulo 17; zero y is valid
    ],
)
def test_reconstruction_matches_independent_polynomial_vectors(points, threshold):
    shares = [Share(x, y, threshold, 17, "key") for x, y in points]

    assert reconstruct_secret(shares) == 5


@pytest.mark.parametrize("count", [0, 1, 2])
def test_reconstruction_rejects_insufficient_shares(count):
    shares = [Share(1, 15, 3, 17, "key"), Share(2, 14, 3, 17, "key")]

    with pytest.raises(ValueError):
        reconstruct_secret(shares[:count])


@pytest.mark.parametrize(
    "change",
    [
        {"secret": 0}, {"secret": 17},
        {"threshold": 0}, {"threshold": 6},
        {"share_count": 0}, {"share_count": 17},
        {"field": 1}, {"key_id": ""},
    ],
)
def test_split_rejects_invalid_parameters(change):
    arguments = dict(secret=5, threshold=3, share_count=5, field=17, key_id="key")
    arguments.update(change)

    with pytest.raises(ValueError):
        split_secret(**arguments)


@pytest.mark.parametrize(
    "change",
    [
        {"secret": True}, {"threshold": True}, {"share_count": True}, {"field": True},
        {"secret": "5"}, {"key_id": None},
    ],
)
def test_split_rejects_invalid_types(change):
    arguments = dict(secret=5, threshold=3, share_count=5, field=17, key_id="key")
    arguments.update(change)

    with pytest.raises(TypeError):
        split_secret(**arguments)


@pytest.mark.parametrize("identical", [False, True])
def test_reconstruction_rejects_duplicate_shares_and_coordinates(identical):
    first = Share(1, 8, 2, 17, "key")
    second = first if identical else replace(first, y=9)

    with pytest.raises(ValueError):
        reconstruct_secret([first, second])


@pytest.mark.parametrize("change", [{"threshold": 1}, {"field": 19}, {"key_id": "other-key"}])
def test_reconstruction_rejects_mixed_metadata(change):
    shares = [Share(1, 8, 2, 17, "key"), Share(2, 11, 2, 17, "key")]
    shares[1] = replace(shares[1], **change)

    with pytest.raises(ValueError):
        reconstruct_secret(shares)


@pytest.mark.parametrize(
    "change",
    [
        {"x": 0}, {"x": 17}, {"y": -1}, {"y": 17},
        {"threshold": 0}, {"field": 1}, {"key_id": ""}, {"key_id": None},
    ],
)
def test_reconstruction_rejects_invalid_share_values(change):
    share = replace(Share(1, 0, 1, 17, "key"), **change)

    with pytest.raises(ValueError):
        reconstruct_secret([share])


@pytest.mark.parametrize("attribute", ["x", "y", "threshold", "field"])
def test_reconstruction_rejects_boolean_numeric_fields(attribute):
    share = replace(Share(1, 0, 1, 17, "key"), **{attribute: True})

    with pytest.raises(TypeError):
        reconstruct_secret([share])


@pytest.mark.parametrize("shares", [(), [None]])
def test_reconstruction_rejects_invalid_input_types(shares):
    with pytest.raises(TypeError):
        reconstruct_secret(shares)
