# Storage module

## Scope

Reading local documents as bytes for signing and signature verification.

## Document functions

### `read_document`

Reads the complete contents of a local file without decoding or normalization.
Available in `client.app.storage.documents`.

```python
read_document(path: str | PathLike[str]) -> bytes
```

| Parameter | Type | Description |
| --- | --- | --- |
| `path` | `str` or `PathLike[str]` | Path to the document, for example a string or `pathlib.Path`. |

**Returns:** The exact file contents as bytes. An empty file returns `b""`.

**Errors:** Propagates file access errors such as `FileNotFoundError`,
`IsADirectoryError`, and `PermissionError`. Unsupported path types raise
`TypeError`.

**Security:** The complete file is loaded into memory. Retain the returned bytes
for the signing request and sign those same bytes after approval. Reading the
path again could load changed contents. Request binding and file size limits
remain the responsibility of the calling application.
