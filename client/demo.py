"""Local demo of SSS key reconstruction followed by ECDSA signing."""

import argparse
from pathlib import Path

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
from client.app.storage.keys import export_public_key
from client.app.storage.signatures import export_signature


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "document",
        type=Path,
        nargs="?",
        default=Path(__file__).resolve().parents[1] / "README.md",
        help="Document to sign (default: project README.md).",
    )
    parser.add_argument(
        "--signature-output",
        type=Path,
        help="Export the detached DER signature to a new file (no overwrite).",
    )
    parser.add_argument(
        "--public-key-output",
        type=Path,
        help="Export the public key to a new PEM file (no overwrite).",
    )
    args = parser.parse_args()
    try:
        document_bytes = read_document(args.document)
    except OSError as error:
        parser.exit(1, f"Could not read document: {error}\n")

    private_key, public_key = generate_key_pair()
    curve = private_key.curve
    shares = split_secret(
        secret=private_key_to_value(private_key),
        threshold=2,
        share_count=3,
        field=field_for_curve(curve),
        key_id=public_key_to_fingerprint(public_key),
    )
    # This local demo keeps shares in memory; no distribution is performed.
    del private_key

    restored_key = int_to_private_key(reconstruct_secret(shares[:2]), curve)
    try:
        validate_private_key(restored_key, public_key)
        signature = sign(restored_key, document_bytes)
    finally:
        del restored_key
        shares.clear()

    signature_valid = verify(public_key, document_bytes, signature)
    changed_document_valid = verify(
        public_key, document_bytes + b"changed", signature
    )

    print(f"Document: {args.document} ({len(document_bytes)} bytes)")
    print("Key reconstructed and validated using 2 of 3 shares.")
    print(f"Signature valid: {signature_valid}")
    print(f"Signature valid for changed document: {changed_document_valid}")

    if not signature_valid:
        parser.exit(1, "Verification failed for the original document.\n")
    if changed_document_valid:
        parser.exit(1, "Verification incorrectly accepted the changed document.\n")

    if args.signature_output is not None:
        try:
            export_signature(args.signature_output, signature)
        except OSError as error:
            parser.exit(1, f"Could not export signature: {error}\n")
        print(f"DER signature exported to: {args.signature_output}")

    if args.public_key_output is not None:
        try:
            export_public_key(args.public_key_output, public_key)
        except OSError as error:
            parser.exit(1, f"Could not export public key: {error}\n")
        print(f"PEM public key exported to: {args.public_key_output}")


if __name__ == "__main__":
    main()
