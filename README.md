# Group Document Signing with Shamir Secret Sharing and ECDSA

## Local demo

With the dependencies from `client/requirements.txt` installed, run from the
repository root:

```sh
python -m client.demo
python -m client.demo /path/to/document.pdf
```

The default document is this README. The demo reads file as raw bytes,
generates a P-256 key, splits its private scalar into three shares, reconstructs
it using two shares, validates the reconstructed key, and signs using
ECDSA/SHA-256. It then verifies the signature and shows that a changed document
fails verification. The demo exits with an error if either verification check
returns an unexpected result.

This is a very early in-memory demonstration, without participant approvals, encrypted
share storage, or network distribution. It writes no keys, shares, or signatures
to disk.
