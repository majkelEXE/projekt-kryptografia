"""Default locations of the files read by the server."""

from pathlib import Path

from server.app.core.config import SERVER_DIR, Settings

EXPECTED_SERVER_DIR = Path(__file__).resolve().parents[1]


def test_server_dir_is_the_server_package():
    assert SERVER_DIR == EXPECTED_SERVER_DIR
    assert (SERVER_DIR / ".env.example").is_file()


def test_default_files_live_in_the_server_directory():
    fields = Settings.model_fields

    assert Settings.model_config["env_file"] == EXPECTED_SERVER_DIR / ".env"
    assert fields["database_path"].default == EXPECTED_SERVER_DIR / "server.db"
    assert fields["tls_certfile"].default == EXPECTED_SERVER_DIR / "certs" / "server.crt"
    assert fields["tls_keyfile"].default == EXPECTED_SERVER_DIR / "certs" / "server.key"
