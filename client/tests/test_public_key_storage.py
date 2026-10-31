"""Public-key files preserve key identity and reject unsupported inputs."""

from pathlib import Path

import pytest
from cryptography.hazmat.primitives.asymmetric import ec, ed25519, rsa
from cryptography.hazmat.primitives.serialization import (
    Encoding,
    NoEncryption,
    PrivateFormat,
    PublicFormat,
)

from client import demo
from client.app.crypto.keys import generate_key_pair, public_key_to_fingerprint
from client.app.crypto.signatures import sign, verify
from client.app.storage.keys import export_public_key, import_public_key


@pytest.mark.parametrize("curve", [ec.SECP256R1(), ec.SECP384R1(), ec.SECP521R1()])
@pytest.mark.parametrize("string_path", [False, True])
def test_exported_public_key_preserves_identity_and_verifies(tmp_path, curve, string_path):
    private_key, public_key = generate_key_pair(curve)
    path = tmp_path / "public.pem"
    document = b"\x00\xffDocument\r\n"
    signature = sign(private_key, document)

    export_public_key(str(path) if string_path else path, public_key)

    encoded = path.read_bytes()
    assert encoded.startswith(b"-----BEGIN PUBLIC KEY-----\n")
    assert encoded.endswith(b"-----END PUBLIC KEY-----\n")
    loaded = import_public_key(str(path) if string_path else path)
    assert isinstance(loaded, ec.EllipticCurvePublicKey)
    assert loaded.public_numbers() == public_key.public_numbers()
    assert public_key_to_fingerprint(loaded) == public_key_to_fingerprint(public_key)
    assert verify(loaded, document, signature)
    assert not verify(loaded, document + b"changed", signature)


@pytest.mark.parametrize(
    "encoded",
    [b"", b"invalid PEM", b"-----BEGIN PUBLIC KEY-----\ninvalid\n-----END PUBLIC KEY-----\n"],
)
def test_import_rejects_malformed_pem(tmp_path, encoded):
    path = tmp_path / "public.pem"
    path.write_bytes(encoded)

    with pytest.raises(ValueError):
        import_public_key(path)

    assert path.read_bytes() == encoded


@pytest.mark.parametrize("curve", [ec.BrainpoolP256R1(), ec.SECP256K1()])
def test_import_rejects_unsupported_curve(tmp_path, curve):
    public_key = ec.derive_private_key(67, curve).public_key()
    path = tmp_path / "public.pem"
    path.write_bytes(
        public_key.public_bytes(Encoding.PEM, PublicFormat.SubjectPublicKeyInfo)
    )

    with pytest.raises(ValueError, match="Unsupported elliptic curve"):
        import_public_key(path)


@pytest.mark.parametrize("key_type", ["rsa", "ed25519"])
def test_import_rejects_non_ec_public_key(tmp_path, key_type):
    if key_type == "rsa":
        public_key = rsa.generate_private_key(
            public_exponent=65537, key_size=2048
        ).public_key()
    else:
        public_key = ed25519.Ed25519PublicKey.from_public_bytes(b"\x01" * 32)
    path = tmp_path / "public.pem"
    path.write_bytes(
        public_key.public_bytes(Encoding.PEM, PublicFormat.SubjectPublicKeyInfo)
    )

    with pytest.raises(TypeError, match="ECDSA public key"):
        import_public_key(path)


def test_import_rejects_private_key_pem(tmp_path):
    # A fixed synthetic scalar is used only to exercise private-key rejection.
    private_key = ec.derive_private_key(67, ec.SECP256R1())
    path = tmp_path / "private.pem"
    path.write_bytes(
        private_key.private_bytes(Encoding.PEM, PrivateFormat.PKCS8, NoEncryption())
    )

    with pytest.raises(ValueError):
        import_public_key(path)


def test_import_missing_public_key_raises(tmp_path):
    with pytest.raises(FileNotFoundError):
        import_public_key(tmp_path / "missing.pem")


def test_import_directory_raises(tmp_path):
    with pytest.raises(IsADirectoryError):
        import_public_key(tmp_path)


@pytest.mark.parametrize("path", [None, 67, b"public.pem"])
def test_import_invalid_path_type_raises(path):
    with pytest.raises(TypeError):
        import_public_key(path)


def test_export_does_not_overwrite_existing_file(tmp_path):
    _, public_key = generate_key_pair()
    path = tmp_path / "public.pem"
    path.write_bytes(b"existing file")

    with pytest.raises(FileExistsError):
        export_public_key(path, public_key)

    assert path.read_bytes() == b"existing file"


@pytest.mark.parametrize("public_key", [None, "public key", b"public key", 67])
def test_invalid_public_key_rejected_before_file_creation(tmp_path, public_key):
    path = tmp_path / "public.pem"

    with pytest.raises(TypeError, match="ECDSA public key"):
        export_public_key(path, public_key)

    assert not path.exists()


def test_private_key_rejected_before_file_creation(tmp_path):
    private_key, _ = generate_key_pair()
    path = tmp_path / "public.pem"

    with pytest.raises(TypeError, match="ECDSA public key"):
        export_public_key(path, private_key)

    assert not path.exists()


def test_export_propagates_missing_parent_error(tmp_path):
    _, public_key = generate_key_pair()

    with pytest.raises(FileNotFoundError):
        export_public_key(tmp_path / "missing" / "public.pem", public_key)


def _fail_public_key_output(monkeypatch, path, failure_stage):
    real_open = Path.open

    class FailingWriter:
        def __init__(self, output):
            self.output = output

        def __enter__(self):
            return self

        def __exit__(self, *args):
            self.output.close()
            if failure_stage == "close":
                raise OSError("Simulated close failure")

        def write(self, data):
            if failure_stage == "write":
                self.output.write(data[:10])
                raise OSError("Simulated write failure")
            return self.output.write(data)

    def failing_open(destination, mode="r", *args, **kwargs):
        output = real_open(destination, mode, *args, **kwargs)
        if destination == path and mode == "xb":
            return FailingWriter(output)
        return output

    monkeypatch.setattr(Path, "open", failing_open)


@pytest.mark.parametrize("failure_stage", ["write", "close"])
def test_export_removes_file_after_output_failure(tmp_path, monkeypatch, failure_stage):
    _, public_key = generate_key_pair()
    path = tmp_path / "public.pem"
    _fail_public_key_output(monkeypatch, path, failure_stage)

    with pytest.raises(OSError, match=f"Simulated {failure_stage} failure"):
        export_public_key(path, public_key)

    assert not path.exists()


@pytest.mark.parametrize("failure_stage", ["write", "close"])
@pytest.mark.parametrize("directory_exists", [False, True])
def test_generation_cleans_failed_public_key_export(
    tmp_path, monkeypatch, failure_stage, directory_exists
):
    directory = tmp_path / "keyset"
    if directory_exists:
        directory.mkdir()
        (directory / "notes.txt").write_bytes(b"Existing unrelated file")
    _fail_public_key_output(monkeypatch, directory / "public.pem", failure_stage)

    with pytest.raises(OSError, match=f"Simulated {failure_stage} failure"):
        demo._generate_key_file(directory, 3, 5)

    if directory_exists:
        assert {path.name for path in directory.iterdir()} == {"notes.txt"}
        assert (directory / "notes.txt").read_bytes() == b"Existing unrelated file"
    else:
        assert not directory.exists()


@pytest.mark.parametrize("target_exists", [False, True])
def test_export_rejects_symlinks_without_changing_target(tmp_path, target_exists):
    _, public_key = generate_key_pair()
    target = tmp_path / "target.pem"
    if target_exists:
        target.write_bytes(b"Existing target")
    path = tmp_path / "public.pem"
    path.symlink_to(target)

    with pytest.raises(FileExistsError):
        export_public_key(path, public_key)

    assert path.is_symlink()
    if target_exists:
        assert target.read_bytes() == b"Existing target"
    else:
        assert not target.exists()
