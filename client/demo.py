"""Generate key pair and shares, sign documents using saved shares or verify signatures."""

import argparse
import sys
from contextlib import suppress
from pathlib import Path

from cryptography.exceptions import UnsupportedAlgorithm

from common.crypto.keys import (
    field_for_curve,
    generate_key_pair,
    int_to_private_key,
    private_key_to_value,
    public_key_to_fingerprint,
    validate_private_key,
)
from common.crypto.signatures import sign, verify
from common.crypto.sss import reconstruct_secret, split_secret
from client.app.storage.documents import read_document
from client.app.storage.keys import export_public_key, import_public_key
from client.app.storage.shares import export_share, read_share
from client.app.storage.signatures import export_signature, read_signature


def _create_directories(directory: Path) -> list[Path]:
    """Create missing directories with owner-only access and return those created here."""
    missing = [path for path in (directory, *directory.parents) if not path.exists()]
    created = []
    try:
        for path in reversed(missing):
            try:
                path.mkdir(mode=0o700)
            except FileExistsError:
                # Another process may have created it; it is not ours to remove.
                pass
            else:
                created.append(path)
        if not directory.is_dir():
            raise FileExistsError(f"Output path {directory} is not a directory.")
    except BaseException:
        for path in reversed(created):
            with suppress(OSError):
                path.rmdir()
        raise
    return created


def _generate_key_file(output_directory: Path, threshold: int, share_count: int) -> None:
    """Generate a key pair and shares, and export the public key and shares to files."""
    if not 1 <= threshold <= share_count:
        raise ValueError("Threshold and share count must satisfy 1 <= threshold <= share_count.")

    created_directories = _create_directories(output_directory)

    public_key_path = output_directory / "public.pem"
    private_key = None
    shares = []
    share_paths = [output_directory / f"share-{i}.json" for i in range(1, share_count + 1)]
    exported_paths = []

    try:
        # Generate key pair and shares
        private_key, public_key = generate_key_pair()
        shares = split_secret(
            secret=private_key_to_value(private_key),
            threshold=threshold,
            share_count=share_count,
            field=field_for_curve(private_key.curve),
            key_id=public_key_to_fingerprint(public_key)
        )
        export_public_key(public_key_path, public_key)
        exported_paths.append(public_key_path)
        for index, path in enumerate(share_paths):
            export_share(path, shares[index])
            exported_paths.append(path)


    except BaseException:
        # Remove new outputs without replacing the original error if cleanup fails.
        for path in exported_paths:
            with suppress(OSError):
                path.unlink(missing_ok=True)
        for directory in reversed(created_directories):
            with suppress(OSError):
                directory.rmdir()
        raise   # reraise the exception
    finally:
        # Clear protected data
        del private_key
        shares.clear()

    print(f"Generated a P-256 key with a threshold of {threshold} and {share_count} shares.")
    print(f"PEM public key: {public_key_path}")
    for path in share_paths:
        print(f"Share: {path}")


def _sign_document(document_path: Path, public_key_path: Path, share_paths: list[Path], output_path: Path) -> None:
    """Sign a document using a reconstructed key from shares."""
    if output_path.exists() or output_path.is_symlink():
        raise FileExistsError(f"Output file {output_path} already exists.")

    document = read_document(document_path)
    public_key = import_public_key(public_key_path)
    # Compare the expected key ID and field with the shares to ensure they match the public key
    expected_key_id = public_key_to_fingerprint(public_key)
    expected_field = field_for_curve(public_key.curve)
    shares = []

    try:
        for path in share_paths:
            shares.append(read_share(path))
        if any(
            share.key_id != expected_key_id or share.field != expected_field
            for share in shares
        ):
            raise ValueError("Shares do not match the supplied public key.")
        restored_key = int_to_private_key(reconstruct_secret(shares), public_key.curve)
        try:
            validate_private_key(restored_key, public_key)  # validate the reconstructed key against the public key
            signature = sign(restored_key, document)
        finally:
            del restored_key
    finally:
        shares.clear()

    if not verify(public_key, document, signature):
        raise ValueError("Verification failed for the generated signature.")
    export_signature(output_path, signature)
    print(f"Key reconstructed and validated using {len(share_paths)} shares.")
    print(f"DER signature: {output_path}")


def main(argv: list[str] | None = None) -> int:
    # top-level parser
    parser = argparse.ArgumentParser(description=__doc__)

    # subparsers
    actions = parser.add_subparsers(dest="action", required=True)

    # generating parser
    generating = actions.add_parser(name="generate", help="Generate a pair of keys and export the public key and shares.")
    generating.add_argument("output_directory", type=Path, help="Directory to store the generated public key with shares.")
    generating.add_argument("--threshold", type=int, default=3, help="Minimum shares required to reconstruct the key (default: 3).")
    generating.add_argument("--shares", type=int, default=5, help="Number of shares to generate (default: 5).")

    # signing parser
    signing = actions.add_parser(name="sign", help="Sign a document using a reconstructed key from shares.")
    signing.add_argument("document_path", type=Path, help="Path to the document to sign.")
    signing.add_argument("public_key_path", type=Path, help="Path to the public key file, used to validate the reconstructed key.")
    signing.add_argument("share_paths", type=Path, nargs="+", help="Share paths used for the key reconstruction")
    signing.add_argument(
        "--output", type=Path,
        help="Signature destination (default: DOCUMENT_NAME.sig in the working directory).",
    )

    # verification parser
    verification = actions.add_parser(name="verify", help="Verify a document using a signature and public key.")
    verification.add_argument("document_path", type=Path, help="Path to the document to verify.")
    verification.add_argument("signature_path", type=Path, help="Path to the signature file.")
    verification.add_argument("public_key_path", type=Path, help="Path to the public key file used to verify the signature.")

    args = parser.parse_args(argv)

    try:
        if args.action == "generate":
            _generate_key_file(args.output_directory, args.threshold, args.shares)
            return 0
        elif args.action == "sign":
            _sign_document(
                document_path=args.document_path,
                public_key_path=args.public_key_path,
                share_paths=args.share_paths,
                output_path=(
                    args.output
                    if args.output is not None
                    else Path(args.document_path.name + ".sig")
                ),
            )
            return 0
        elif args.action == "verify":
            valid = verify(
                public_key=import_public_key(args.public_key_path),
                document_bytes=read_document(args.document_path),
                signature=read_signature(args.signature_path)
            )
            if valid:
                print("Signature is valid.")
                return 0
            else:
                print("Signature is INVALID.")
                return 1
    except (OSError, ValueError, TypeError, UnsupportedAlgorithm) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 2



if __name__ == "__main__":
    raise SystemExit(main())
