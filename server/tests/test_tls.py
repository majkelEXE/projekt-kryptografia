"""Certificate generation and HTTPS connections that pin the server certificate."""

import ipaddress
import socket
import ssl
import stat
import threading
import time
import urllib.error
import urllib.request

import pytest
import uvicorn
from cryptography import x509
from cryptography.hazmat.primitives.serialization import load_pem_private_key

from server.app.main import app
from server.generate_cert import CERT_FILENAME, KEY_FILENAME, generate, main


def _alternative_names(certificate: x509.Certificate) -> set[str]:
    names = certificate.extensions.get_extension_for_class(x509.SubjectAlternativeName).value
    return {str(name.value) for name in names}


def test_certificate_covers_default_and_given_hosts(tmp_path):
    certificate = generate(tmp_path, ["192.168.1.100", "serwer.local", "127.0.0.1"])

    assert _alternative_names(certificate) == {
        "localhost",
        "127.0.0.1",
        "192.168.1.100",
        "serwer.local",
    }
    ip_names = certificate.extensions.get_extension_for_class(
        x509.SubjectAlternativeName
    ).value.get_values_for_type(x509.IPAddress)
    assert ipaddress.ip_address("192.168.1.100") in ip_names


def test_files_match_and_key_is_private(tmp_path):
    certificate = generate(tmp_path, [])

    key_path = tmp_path / KEY_FILENAME
    key = load_pem_private_key(key_path.read_bytes(), password=None)
    stored = x509.load_pem_x509_certificate((tmp_path / CERT_FILENAME).read_bytes())
    assert stored == certificate
    assert key.public_key() == certificate.public_key()
    assert stat.S_IMODE(key_path.stat().st_mode) == 0o600
    certificate.verify_directly_issued_by(certificate)


def test_existing_files_are_not_overwritten(tmp_path, capsys):
    assert main(["--output-dir", str(tmp_path)]) == 0
    original = (tmp_path / KEY_FILENAME).read_bytes()

    assert main(["--output-dir", str(tmp_path)]) == 1
    assert (tmp_path / KEY_FILENAME).read_bytes() == original
    assert "already exists" in capsys.readouterr().err


@pytest.fixture(scope="module")
def https_server(tmp_path_factory):
    cert_dir = tmp_path_factory.mktemp("certs")
    generate(cert_dir, [])
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        port = probe.getsockname()[1]

    config = uvicorn.Config(
        app,
        host="127.0.0.1",
        port=port,
        ssl_certfile=cert_dir / CERT_FILENAME,
        ssl_keyfile=cert_dir / KEY_FILENAME,
        log_level="warning",
    )
    server = uvicorn.Server(config)
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()
    deadline = time.monotonic() + 10
    while not server.started:
        if time.monotonic() > deadline:
            raise RuntimeError("HTTPS server did not start")
        time.sleep(0.05)
    yield port, cert_dir / CERT_FILENAME
    server.should_exit = True
    thread.join(timeout=10)


def _get_health(port: int, context: ssl.SSLContext, host: str = "127.0.0.1") -> bytes:
    opener = urllib.request.build_opener(
        urllib.request.ProxyHandler({}), urllib.request.HTTPSHandler(context=context)
    )
    with opener.open(f"https://{host}:{port}/health", timeout=5) as response:
        return response.read()


def _pinned_context(cert_path) -> ssl.SSLContext:
    context = ssl.create_default_context(cafile=cert_path)
    context.verify_flags |= ssl.VERIFY_X509_STRICT
    return context


@pytest.mark.parametrize("host", ["127.0.0.1", "localhost"])
def test_client_pinning_the_certificate_connects(https_server, host):
    port, cert_path = https_server

    assert _get_health(port, _pinned_context(cert_path), host) == b'{"status":"ok"}'


def test_client_with_public_authorities_rejects_the_server(https_server):
    port, _ = https_server

    with pytest.raises(urllib.error.URLError, match="CERTIFICATE_VERIFY_FAILED"):
        _get_health(port, ssl.create_default_context())


def test_client_pinning_another_certificate_rejects_the_server(https_server, tmp_path):
    port, _ = https_server
    generate(tmp_path, [])

    with pytest.raises(urllib.error.URLError, match="CERTIFICATE_VERIFY_FAILED"):
        _get_health(port, _pinned_context(tmp_path / CERT_FILENAME))
