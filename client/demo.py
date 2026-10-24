"""Sign documents using the local SSS demo or verify saved signatures."""

import argparse
import sys
from pathlib import Path

from cryptography.exceptions import UnsupportedAlgorithm

from client.app.crypto.keys import (
    field_for_curve,
    generate_key_pair,
    int_to_private_key,
    private_key_to_value,
    public_key_to_fingerprint,
    validate_private_key,
)
from client.app.crypto.signatures import sign, verify
from client.app.crypto.sss import reconstruct_secret, split_secret
from client.app.storage.documents import read_document
from client.app.storage.keys import export_public_key, import_public_key
from client.app.storage.signatures import export_signature, read_signature


def _sign_document(document_path: Path) -> None:
    document = read_document(document_path)
    signature_path = Path(f"{document_path}.sig")
    public_key_path = Path(f"{document_path}.pub.pem")
    for output in (signature_path, public_key_path):
        if output.exists() or output.is_symlink():
            raise FileExistsError(f"Output already exists: {output}")

    private_key, public_key = generate_key_pair()
    curve = private_key.curve
    try:
        shares = split_secret(
            secret=private_key_to_value(private_key),
            threshold=2,
            share_count=3,
            field=field_for_curve(curve),
            key_id=public_key_to_fingerprint(public_key),
        )
    finally:
        del private_key

    try:
        restored_key = int_to_private_key(reconstruct_secret(shares[:2]), curve)
        try:
            validate_private_key(restored_key, public_key)
            signature = sign(restored_key, document)
        finally:
            del restored_key
    finally:
        shares.clear()

    if not verify(public_key, document, signature):
        raise ValueError("Verification failed for the generated signature.")
    export_signature(signature_path, signature)
    export_public_key(public_key_path, public_key)
    print("Key reconstructed and validated using 2 of 3 shares.")
    print(f"DER signature: {signature_path}")
    print(f"PEM public key: {public_key_path}")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    signing = commands.add_parser("sign", help="Sign a document and export its signature and public key.")
    signing.add_argument("document", type=Path, help="Document to sign.")
    verification = commands.add_parser("verify", help="Verify a document using a signature and public key.")
    verification.add_argument("document", type=Path, help="Document to verify.")
    verification.add_argument("signature", type=Path, help="DER signature file.")
    verification.add_argument("public_key", type=Path, help="Trusted PEM public-key file.")
    args = parser.parse_args(argv)
    try:
        if args.command == "sign":
            _sign_document(args.document)
            return 0
        valid = verify(
            import_public_key(args.public_key),
            read_document(args.document),
            read_signature(args.signature),
        )
        print("Signature valid." if valid else "Signature INVALID.")
        return 0 if valid else 1
    except (OSError, ValueError, TypeError, UnsupportedAlgorithm) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
