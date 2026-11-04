"""Generate the self-signed TLS certificate and private key of the server.

    python -m server.generate_cert --host 192.168.1.100

Clients pin server.crt instead of trusting public certificate authorities,
and they check that the address they connect to is listed in it. Pass every
address the clients will use; localhost and 127.0.0.1 are always included.
"""

import argparse
import ipaddress
import os
import sys
from datetime import UTC, datetime, timedelta
from pathlib import Path

from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.x509.oid import ExtendedKeyUsageOID, NameOID

CERT_DIR = Path(__file__).resolve().parent / "certs"
CERT_FILENAME = "server.crt"
KEY_FILENAME = "server.key"
DEFAULT_HOSTS = ("localhost", "127.0.0.1")
VALID_DAYS = 365


def _subject_alternative_name(host: str) -> x509.GeneralName:
    try:
        return x509.IPAddress(ipaddress.ip_address(host))
    except ValueError:
        return x509.DNSName(host)


def build_certificate(
    private_key: ec.EllipticCurvePrivateKey, hosts: list[str], now: datetime
) -> x509.Certificate:
    """Self-signed server certificate valid for the given hosts and IP addresses."""
    name = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, "SSS Group Signing Server")])
    public_key = private_key.public_key()
    return (
        x509.CertificateBuilder()
        .subject_name(name)
        .issuer_name(name)
        .public_key(public_key)
        .serial_number(x509.random_serial_number())
        .not_valid_before(now - timedelta(minutes=5))
        .not_valid_after(now + timedelta(days=VALID_DAYS))
        .add_extension(
            x509.SubjectAlternativeName([_subject_alternative_name(h) for h in hosts]),
            critical=False,
        )
        .add_extension(x509.BasicConstraints(ca=False, path_length=None), critical=True)
        .add_extension(
            x509.KeyUsage(
                digital_signature=True,
                content_commitment=False,
                key_encipherment=False,
                data_encipherment=False,
                key_agreement=False,
                key_cert_sign=False,
                crl_sign=False,
                encipher_only=False,
                decipher_only=False,
            ),
            critical=True,
        )
        .add_extension(x509.ExtendedKeyUsage([ExtendedKeyUsageOID.SERVER_AUTH]), critical=False)
        .add_extension(x509.SubjectKeyIdentifier.from_public_key(public_key), critical=False)
        .add_extension(
            x509.AuthorityKeyIdentifier.from_issuer_public_key(public_key), critical=False
        )
        .sign(private_key, hashes.SHA256())
    )


def generate(output_dir: Path, hosts: list[str]) -> x509.Certificate:
    """Write server.key (owner-only) and server.crt without overwriting existing files."""
    hosts = list(dict.fromkeys([*DEFAULT_HOSTS, *hosts]))
    private_key = ec.generate_private_key(ec.SECP256R1())
    certificate = build_certificate(private_key, hosts, datetime.now(UTC))

    output_dir.mkdir(parents=True, exist_ok=True)
    cert_path, key_path = output_dir / CERT_FILENAME, output_dir / KEY_FILENAME
    for path in (cert_path, key_path):
        if path.exists():
            raise FileExistsError(f"{path} already exists")

    key_pem = private_key.private_bytes(
        serialization.Encoding.PEM,
        serialization.PrivateFormat.PKCS8,
        serialization.NoEncryption(),
    )
    descriptor = os.open(key_path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    try:
        with os.fdopen(descriptor, "wb") as key_file:
            key_file.write(key_pem)
        cert_path.write_bytes(certificate.public_bytes(serialization.Encoding.PEM))
    except BaseException:
        key_path.unlink(missing_ok=True)
        raise
    return certificate


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument(
        "--host",
        action="append",
        default=[],
        help="IP address or hostname the clients use; repeat for several",
    )
    parser.add_argument("--output-dir", type=Path, default=CERT_DIR)
    args = parser.parse_args(argv)

    try:
        certificate = generate(args.output_dir, args.host)
    except FileExistsError as error:
        print(f"{error}. Remove both files to generate a new certificate.", file=sys.stderr)
        return 1

    names = certificate.extensions.get_extension_for_class(x509.SubjectAlternativeName).value
    fingerprint = certificate.fingerprint(hashes.SHA256()).hex(":").upper()
    print(f"Certificate: {args.output_dir / CERT_FILENAME}")
    print(f"Private key: {args.output_dir / KEY_FILENAME} (keep it on the server)")
    print("Valid for:   " + ", ".join(str(name.value) for name in names))
    print(f"SHA-256:     {fingerprint}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
