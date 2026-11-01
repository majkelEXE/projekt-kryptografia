"""Documents retain their exact bytes before hashing and signing."""

import pytest

from client.app.storage.documents import read_document


@pytest.mark.parametrize(
    "content,string_path",
    [(bytes(range(256)) + b"a\r\nb\nc\r", False), (b"", True)],
)
def test_document_read_preserves_exact_bytes(tmp_path, content, string_path):
    path = tmp_path / "document.bin"
    path.write_bytes(content)

    assert read_document(str(path) if string_path else path) == content
