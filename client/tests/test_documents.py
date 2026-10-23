"""Document bytes must survive file reading unchanged for signing."""

import pytest

from client.app.storage.documents import read_document


@pytest.mark.parametrize("content", [b"", bytes(range(256)), b"a\r\nb\nc\r"])
@pytest.mark.parametrize("string_path", [False, True])
def test_read_preserves_exact_bytes(tmp_path, content, string_path):
    path = tmp_path / "document.bin"
    path.write_bytes(content)
    assert read_document(str(path) if string_path else path) == content


def test_missing_document_raises(tmp_path):
    with pytest.raises(FileNotFoundError):
        read_document(tmp_path / "missing")


def test_directory_is_not_a_document(tmp_path):
    with pytest.raises(IsADirectoryError):
        read_document(tmp_path)
