"""Generate key pair and shares, sign documents using saved shares or verify signatures."""

import argparse
from pathlib import Path
import sys

from client.app.crypto.keys import (
    generate_key_pair,
    private_key_to_value,
    public_key_to_fingerprint,
    field_for_curve
)
from client.app.crypto.sss import split_secret
from client.app.storage.keys import export_public_key
from client.app.storage.shares import export_share


def _generate_key_file(output_directory: Path, threshold: int, share_count: int) -> None:
    """Generate a key pair and shares, and export the public key and shares to files."""
    if not 1 <= threshold <= share_count:
        raise ValueError("Threshold and share count must satisfy 1 <= threshold <= share_count.")

    output_directory.mkdir(mode=0o700, parents=True, exist_ok=True) # Owner only permissions

    public_key_path = output_directory / "public.pem"
    shares = []
    share_paths = [output_directory / f"share_{i}.json" for i in range(1, share_count + 1)]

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
        for index, path in enumerate(share_paths):
            export_share(path, shares[index])


    except BaseException:
        # Remove created paths
        public_key_path.unlink(missing_ok=True)
        for share_path in share_paths:
            share_path.unlink(missing_ok=True)
        output_directory.rmdir()
        raise   # reraise the exception
    finally:
        # Clear protected data
        del private_key
        shares.clear()

    print(f"Generated a P-256 key with a threshold of {threshold} and {share_count} shares.")
    print(f"PEM public key: {public_key_path}")
    for path in share_paths:
        print(f"Shares: {path}")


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
    signing.add_argument("document_path", type=Path, help="Path to the document to sing")
    signing.add_argument("public_key_path", type=Path, help="Path to the public key file, used to validate the reconstructed key.")
    signing.add_argument("share_paths", type=Path, nargs="+", help="Share paths used for the key reconstruction")
    signing.add_argument("--output", type=Path, help="Signature destination (default: DOCUMENT.sig).")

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
            return 0
        elif args.action == "verify":
            return 0
    except (ValueError) as error:
        print(f"Error: {error}", file=sys.stderr)



if __name__ == "__main__":
    main()