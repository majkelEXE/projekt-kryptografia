# Group Document Signing with Shamir Secret Sharing and ECDSA

## Local demo

Run from the repository root using the virtual environment:

```sh
python3 -m client.demo generate keyset --threshold 3 --shares 5
```

`generate DIRECTORY [--threshold K] [--shares N]` generates a fresh P-256 key
pair and splits the private scalar into `N` shares with threshold `K`. Defaults
are 3 of 5. It creates a new directory containing:

- `public.pem`: PEM public key using SubjectPublicKeyInfo
- `share-1.json` through `share-N.json`: individual, unencrypted JSON shares

Share files are plaintext and have no integrity protection.


## Tests

```sh
python3 -m pytest client/tests -q
```
