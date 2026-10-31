"""Signing saves its default output in the current working directory."""

import pytest

from client import demo


@pytest.fixture
def signing_input(tmp_path):
    keyset = tmp_path / "keyset"
    assert demo.main(["generate", str(keyset)]) == 0
    documents = tmp_path / "documents"
    documents.mkdir()
    document = documents / "annual report.pdf"
    document.write_bytes(b"Synthetic document for signing")
    arguments = [
        "sign", str(document), str(keyset / "public.pem"),
        *(str(keyset / f"share-{index}.json") for index in (1, 3, 5)),
    ]
    return document, keyset / "public.pem", arguments


def test_default_signature_is_saved_in_working_directory(
    tmp_path, monkeypatch, signing_input
):
    document, public_key, arguments = signing_input
    monkeypatch.chdir(tmp_path)

    assert demo.main(arguments) == 0

    signature = tmp_path / "annual report.pdf.sig"
    assert signature.is_file()
    assert not (document.parent / "annual report.pdf.sig").exists()
    assert demo.main(["verify", str(document), str(signature), str(public_key)]) == 0


def test_explicit_output_overrides_default_location(tmp_path, monkeypatch, signing_input):
    document, public_key, arguments = signing_input
    monkeypatch.chdir(tmp_path)
    output_directory = tmp_path / "signatures"
    output_directory.mkdir()

    assert demo.main([*arguments, "--output", "signatures/custom.sig"]) == 0

    signature = output_directory / "custom.sig"
    assert not (tmp_path / "annual report.pdf.sig").exists()
    assert not (document.parent / "annual report.pdf.sig").exists()
    assert demo.main(["verify", str(document), str(signature), str(public_key)]) == 0


def test_existing_default_signature_is_preserved(tmp_path, monkeypatch, signing_input):
    document, _, arguments = signing_input
    monkeypatch.chdir(tmp_path)
    signature = tmp_path / "annual report.pdf.sig"
    signature.write_bytes(b"Existing output")

    assert demo.main(arguments) == 2

    assert signature.read_bytes() == b"Existing output"
    assert not (document.parent / "annual report.pdf.sig").exists()
