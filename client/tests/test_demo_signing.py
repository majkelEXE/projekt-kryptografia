"""CLI signing and verification enforce key bindings and output contracts."""

import json
from dataclasses import replace
from pathlib import Path

import pytest
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.hazmat.primitives.asymmetric.utils import (
    decode_dss_signature,
    encode_dss_signature,
)

from client import demo
from common.crypto.serialization import serialize_share
from client.app.storage.keys import export_public_key, import_public_key
from client.app.storage.shares import read_share


@pytest.fixture
def signing_input(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    keyset = tmp_path / "keyset"
    assert demo.main(["generate", str(keyset)]) == 0
    documents = tmp_path / "documents"
    documents.mkdir()
    document = documents / "annual report.pdf"
    document.write_bytes(b"\x00\xffSynthetic document\r\n")
    arguments = [
        "sign", str(document), str(keyset / "public.pem"),
        *(str(keyset / f"share-{index}.json") for index in (1, 3, 5)),
    ]
    return document, keyset / "public.pem", arguments


def test_generate_sign_verify_uses_working_directory(tmp_path, signing_input):
    document, public_key, arguments = signing_input
    original_document = document.read_bytes()

    assert demo.main(arguments) == 0

    signature = tmp_path / "annual report.pdf.sig"
    assert signature.is_file()
    assert document.read_bytes() == original_document
    assert not (document.parent / "annual report.pdf.sig").exists()
    assert demo.main(["verify", str(document), str(signature), str(public_key)]) == 0


def test_explicit_output_overrides_default_location(tmp_path, signing_input):
    document, public_key, arguments = signing_input
    output_directory = tmp_path / "signatures"
    output_directory.mkdir()

    assert demo.main([*arguments, "--output", "signatures/custom.sig"]) == 0

    signature = output_directory / "custom.sig"
    assert not (tmp_path / "annual report.pdf.sig").exists()
    assert not (document.parent / "annual report.pdf.sig").exists()
    assert demo.main(["verify", str(document), str(signature), str(public_key)]) == 0


def test_existing_default_signature_is_preserved(tmp_path, signing_input):
    document, _, arguments = signing_input
    signature = tmp_path / "annual report.pdf.sig"
    signature.write_bytes(b"Existing output")

    assert demo.main(arguments) == 2

    assert signature.read_bytes() == b"Existing output"
    assert not (document.parent / "annual report.pdf.sig").exists()


@pytest.mark.parametrize("failure", ["insufficient", "duplicate", "key-id", "field", "reconstructed-key"])
def test_invalid_shares_do_not_produce_signature(tmp_path, signing_input, failure):
    document, public_key_path, arguments = signing_input
    if failure == "insufficient":
        arguments = arguments[:-1]
    elif failure == "duplicate":
        arguments = [*arguments[:-1], arguments[3]]
    else:
        wrong_scalar = 1
        expected = import_public_key(public_key_path)
        if ec.derive_private_key(1, expected.curve).public_key().public_numbers() == expected.public_numbers():
            wrong_scalar = 2
        for filename in arguments[3:]:
            path = Path(filename)
            if failure == "field":
                # serialize_share() refuses a foreign field, so edit the stored JSON.
                payload = json.loads(path.read_bytes())
                payload["field"] = format(ec.SECP384R1().group_order, "x")
                path.write_text(json.dumps(payload))
                continue
            share = read_share(path)
            if failure == "key-id":
                share = replace(share, key_id="unrelated-key")
            else:
                # A constant polynomial reconstructs a valid but unrelated key.
                share = replace(share, y=wrong_scalar)
            path.write_bytes(serialize_share(share))

    assert demo.main(arguments) == 2

    assert not (tmp_path / "annual report.pdf.sig").exists()
    assert not (document.parent / "annual report.pdf.sig").exists()


@pytest.mark.parametrize("failure", ["document", "signature", "public-key"])
def test_verification_rejects_modified_inputs(tmp_path, signing_input, key_pair, failure):
    document, public_key, arguments = signing_input
    assert demo.main(arguments) == 0
    signature = tmp_path / "annual report.pdf.sig"
    if failure == "document":
        document.write_bytes(document.read_bytes() + b"modified")
    elif failure == "signature":
        r, s = decode_dss_signature(signature.read_bytes())
        signature.write_bytes(encode_dss_signature(r, s + 1))
    else:
        unrelated = key_pair[1]
        if unrelated.public_numbers() == import_public_key(public_key).public_numbers():
            unrelated = ec.derive_private_key(69, ec.SECP256R1()).public_key()
        public_key = tmp_path / "unrelated.pem"
        export_public_key(public_key, unrelated)

    assert demo.main(["verify", str(document), str(signature), str(public_key)]) == 1


@pytest.mark.parametrize("content", [b"", b"\x30\x00", b"not a signature"])
def test_malformed_signature_file_is_reported_as_error(tmp_path, signing_input, capsys, content):
    document, public_key, _ = signing_input
    signature = tmp_path / "broken.sig"
    signature.write_bytes(content)
    capsys.readouterr()

    assert demo.main(["verify", str(document), str(signature), str(public_key)]) == 2

    output = capsys.readouterr()
    assert "not a valid DER-encoded ECDSA signature" in output.err
    assert output.out == ""


def test_unreadable_document_returns_file_error_without_signature(tmp_path, signing_input):
    _, _, arguments = signing_input
    arguments = [arguments[0], str(tmp_path / "missing.pdf"), *arguments[2:]]

    assert demo.main(arguments) == 2

    assert not list(tmp_path.glob("*.sig"))
