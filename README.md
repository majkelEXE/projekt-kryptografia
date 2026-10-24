# Group Document Signing with Shamir Secret Sharing and ECDSA

## Local demo

Run from the repository root using the virtual environment:

```sh
.venv/bin/python -m client.demo sign document.pdf
.venv/bin/python -m client.demo verify document.pdf document.pdf.sig document.pdf.pub.pem
```

`sign DOCUMENT` generates a fresh P-256 key, splits it into three shares,
reconstructs it using two shares, validates it and signs the document with
ECDSA/SHA-256. It automatically exports two files beside the document:

- `DOCUMENT.sig`: detached DER-encoded signature
- `DOCUMENT.pub.pem`: PEM public key using SubjectPublicKeyInfo

The original document stays unchanged. Existing output files are rejected before
writing either output. Writes are independent: an I/O failure during export can
leave an earlier output file on disk.

`verify DOCUMENT SIGNATURE PUBLIC_KEY` loads the three files and reports whether
the signature is valid. The public key must come from a trusted source. Verification
supports P-256, P-384 and P-521 and writes no files.

This is an in-memory demonstration without persistent share loading, participant
approvals, encrypted share storage or network distribution. Every signing run
creates a new key. Private keys and shares are not saved and are released after
signing; Python does not guarantee memory erasure.

Use `.venv/bin/python -m client.demo --help` for command help.

| Exit code | Meaning |
| --- | --- |
| `0` | Signing succeeded or the signature is valid. |
| `1` | A well-formed signature does not match the document and public key. |
| `2` | Invalid arguments, file errors, malformed DER/PEM or unsupported keys. |
