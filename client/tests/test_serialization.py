"""Share JSON preserves large integers and rejects invalid wire formats."""

import json
from dataclasses import replace

import pytest
from cryptography.hazmat.primitives.asymmetric import ec

from client.app.crypto.keys import (
    field_for_curve,
    int_to_private_key,
    public_key_to_fingerprint,
    validate_private_key,
)
from client.app.crypto.serialization import (
    MAX_SHARE_JSON_BYTES,
    deserialize_share,
    serialize_share,
)
from client.app.crypto.signatures import sign, verify
from client.app.crypto.sss import Share, reconstruct_secret, split_secret


@pytest.fixture
def share():
    return Share(1, 8, 2, field_for_curve(ec.SECP256R1()), "test-key")


@pytest.mark.parametrize("curve", [ec.SECP256R1(), ec.SECP384R1(), ec.SECP521R1()])
def test_round_trip_preserves_large_coordinates_and_all_metadata(curve):
    field = field_for_curve(curve)
    share = Share(field - 1, field - 2, 3, field, "test-key")

    encoded = serialize_share(share)
    payload = json.loads(encoded)

    assert deserialize_share(encoded) == share
    assert payload == {
        "format": "sss-share", "version": 1, "curve": curve.name,
        "x": format(share.x, "x"), "y": format(share.y, "x"),
        "threshold": 3, "field": format(field, "x"), "key_id": "test-key",
    }


def test_zero_y_threshold_one_and_unicode_key_id_round_trip(share):
    share = replace(share, y=0, threshold=1, key_id="klucz-żółć")

    assert deserialize_share(serialize_share(share)) == share


@pytest.mark.parametrize("curve", [ec.SECP256R1(), ec.SECP384R1(), ec.SECP521R1()])
def test_decoded_shares_reconstruct_a_key_that_signs_and_verifies(curve):
    original = int_to_private_key(67, curve)
    public_key = original.public_key()
    shares = split_secret(67, 2, 3, field_for_curve(curve),
                          public_key_to_fingerprint(public_key))
    restored_shares = [deserialize_share(serialize_share(share)) for share in shares[:2]]
    restored_key = int_to_private_key(reconstruct_secret(restored_shares), curve)

    validate_private_key(restored_key, public_key)
    assert verify(public_key, b"document", sign(restored_key, b"document"))


@pytest.mark.parametrize("value", [None, "share", {}, (1, 8)])
def test_serialize_rejects_non_share_inputs(value):
    with pytest.raises(TypeError):
        serialize_share(value)


@pytest.mark.parametrize("attribute", ["x", "y", "threshold", "field"])
@pytest.mark.parametrize("value", [True, 1.0, "1", None])
def test_serialize_rejects_noninteger_fields(share, attribute, value):
    with pytest.raises(TypeError):
        serialize_share(replace(share, **{attribute: value}))


@pytest.mark.parametrize("change", [
    {"x": 0}, {"x": -1}, {"x": ec.SECP256R1().group_order},
    {"y": -1}, {"y": ec.SECP256R1().group_order},
    {"threshold": 0}, {"threshold": ec.SECP256R1().group_order},
    {"field": 17}, {"key_id": ""}, {"key_id": "\ud800"},
])
def test_serialize_rejects_invalid_values(share, change):
    with pytest.raises(ValueError):
        serialize_share(replace(share, **change))


def test_serialize_rejects_nonstring_key_id(share):
    with pytest.raises(TypeError):
        serialize_share(replace(share, key_id=123))


@pytest.mark.parametrize("value", [None, "{}", {}, bytearray(b"{}")])
def test_deserialize_requires_bytes(value):
    with pytest.raises(TypeError):
        deserialize_share(value)


@pytest.mark.parametrize("encoded", [
    b"", b"not JSON", b"\xff", b"\xff\xfe{\x00}\x00", b"{} trailing", b"{",
    b"null", b"[]", b"true", b"1", b'"text"', b"NaN", b"Infinity",
    b"[" * 1500 + b"]" * 1500,
])
def test_deserialize_rejects_malformed_or_nonobject_json(encoded):
    with pytest.raises(ValueError):
        deserialize_share(encoded)


@pytest.mark.parametrize("change", [
    {"format": "other"}, {"version": 2}, {"version": True}, {"version": 1.0},
    {"curve": "secp256k1"}, {"curve": "secp384r1"}, {"curve": []},
    {"threshold": True}, {"threshold": 2.0}, {"threshold": "2"}, {"threshold": 0},
    {"key_id": ""}, {"key_id": None}, {"key_id": "\ud800"},
    {"x": "0"}, {"y": "-1"}, {"field": "11"},
])
def test_deserialize_rejects_invalid_metadata_and_coordinates(share, change):
    payload = json.loads(serialize_share(share))
    payload.update(change)

    with pytest.raises(ValueError):
        deserialize_share(json.dumps(payload).encode("utf-8"))


@pytest.mark.parametrize("attribute", ["x", "y", "field"])
@pytest.mark.parametrize("value", ["", "01", "A", "0x1", "+1", " 1", "1_0", 1, True, None, "1" * 132])
def test_deserialize_rejects_noncanonical_hex(share, attribute, value):
    payload = json.loads(serialize_share(share))
    payload[attribute] = value

    with pytest.raises(ValueError):
        deserialize_share(json.dumps(payload).encode("utf-8"))


@pytest.mark.parametrize("attribute", ["x", "y"])
def test_deserialize_rejects_coordinates_at_field_boundary(share, attribute):
    payload = json.loads(serialize_share(share))
    payload[attribute] = payload["field"]

    with pytest.raises(ValueError):
        deserialize_share(json.dumps(payload).encode("utf-8"))


def test_deserialize_rejects_missing_extra_and_duplicate_fields(share):
    payload = json.loads(serialize_share(share))
    for attribute in payload:
        incomplete = payload.copy()
        del incomplete[attribute]
        with pytest.raises(ValueError):
            deserialize_share(json.dumps(incomplete).encode("utf-8"))
    payload["share_set_id"] = "not-supported"
    with pytest.raises(ValueError):
        deserialize_share(json.dumps(payload).encode("utf-8"))
    encoded = serialize_share(share)
    for attribute, value in (("version", 1), ("x", "1")):
        duplicate = b"{" + json.dumps(attribute).encode() + b":"
        duplicate += json.dumps(value).encode() + b"," + encoded[1:]
        with pytest.raises(ValueError, match="duplicate"):
            deserialize_share(duplicate)


def test_codec_enforces_size_limit(share):
    with pytest.raises(ValueError, match="size limit"):
        deserialize_share(b" " * (MAX_SHARE_JSON_BYTES + 1))
    with pytest.raises(ValueError, match="size limit"):
        serialize_share(replace(share, key_id="k" * MAX_SHARE_JSON_BYTES))
