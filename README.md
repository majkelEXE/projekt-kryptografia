# Group Document Signing with Shamir Secret Sharing and ECDSA

## Local demo

Run from the repository root using the virtual environment:

## Generation

```sh
python3 -m client.demo generate keyset --threshold 3 --shares 5
```

`generate DIRECTORY [--threshold K] [--shares N]` generates a fresh P-256 key
pair and splits the private scalar into `N` shares with threshold `K`. Defaults
are 3 of 5. The output directory is created if missing; an existing directory
is also accepted. The generated files are:

- `public.pem`: PEM public key using SubjectPublicKeyInfo
- `share-1.json` through `share-N.json`: individual, unencrypted JSON shares

Existing output paths are rejected without overwriting them. Unrelated files
in the directory are preserved. On failure, the command attempts to remove
only files created by the current invocation, including a partially written
public-key file. It also attempts to remove the output directory if it created
it; an existing directory is retained.

## Signing

```sh
python3 -m client.demo sign document.pdf keyset/public.pem \
  keyset/share-1.json keyset/share-3.json keyset/share-5.json
```

`sign DOCUMENT PUBLIC_KEY SHARE [SHARE ...] [--output SIGNATURE]` loads the
selected shares and reconstructs the private key. At least `K` distinct shares
with compatible metadata are required. Their key IDs and fields must match the
supplied public key.

The reconstructed key is validated against the public key before signing the
document with ECDSA/SHA-256. The generated signature is verified before export.
By default, the detached DER signature is saved in the current working
directory using the document's filename plus `.sig`. For example, signing
`/somewhere/document.pdf` creates `document.pdf.sig` in the working directory.
Use `--output PATH` to choose a different destination. Existing output files
are rejected without overwriting them.

## Verification

```sh
python3 -m client.demo verify document.pdf document.pdf.sig keyset/public.pem
```

`verify DOCUMENT SIGNATURE PUBLIC_KEY` reads the document, detached DER signature
and PEM public key, then reports whether the signature is valid. It does not
require shares or a private key and writes no files.

## Exit codes

- `0`: generation or signing succeeded, or the signature is valid
- `1`: the signature is invalid, including malformed signature bytes
- `2`: invalid arguments, shares or public keys, unsupported algorithms, or file errors

## Tests

```sh
python3 -m pytest client/tests -q
```
