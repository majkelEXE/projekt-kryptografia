# Group Document Signing with Shamir Secret Sharing and ECDSA

## Local demo

Run from the repository root using the virtual environment:

## Generation

```sh
python3 -m client.demo generate keyset --threshold 3 --shares 5
```

`generate DIRECTORY [--threshold K] [--shares N]` generates a fresh P-256 key
pair and splits the private scalar into `N` shares with threshold `K`. Defaults
are 3 of 5. It creates a new directory containing:

- `public.pem`: PEM public key using SubjectPublicKeyInfo
- `share-1.json` through `share-N.json`: individual, unencrypted JSON shares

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
By default, the detached DER signature is saved as `DOCUMENT.sig`, for example
`document.pdf.sig`. 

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
