"""The demo exports a matching signature and public key for later verification."""

import subprocess
import sys
from pathlib import Path

from cryptography.hazmat.primitives.serialization import load_pem_public_key

from client.app.crypto.signatures import verify


def test_demo_exports_matching_signature_and_public_key(tmp_path):
    document_path = tmp_path / "document.bin"
    signature_path = tmp_path / "document.bin.sig"
    public_key_path = tmp_path / "public.pem"
    document = b"\x00\xffSaved document\r\n"
    document_path.write_bytes(document)
    command = [
        sys.executable, "-m", "client.demo", str(document_path),
        "--signature-output", str(signature_path),
        "--public-key-output", str(public_key_path),
    ]
    result = subprocess.run(
        command, cwd=Path(__file__).resolve().parents[2], capture_output=True, text=True,
    )

    assert result.returncode == 0, result.stderr
    public_key = load_pem_public_key(public_key_path.read_bytes())
    assert verify(public_key, document, signature_path.read_bytes())
    assert document_path.read_bytes() == document
    assert sorted(path.name for path in tmp_path.iterdir()) == [
        "document.bin", "document.bin.sig", "public.pem",
    ]
