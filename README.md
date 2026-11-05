# Group Document Signing with Shamir Secret Sharing and ECDSA

## Project structure

```text
common/                    used by both the server and the client
├── crypto/
│   ├── sss.py             Shamir Secret Sharing: Share, split_secret, reconstruct_secret
│   ├── keys.py            ECDSA key generation, key ID and key validation
│   ├── signatures.py      ECDSA/SHA-256 signing and verification
│   └── serialization.py   JSON format of a share
└── tests/

server/
├── app/
│   ├── main.py            FastAPI application
│   ├── core/              configuration, database, passwords and JWT, seed accounts
│   ├── models/            SQLAlchemy tables, one file per area, statuses in enums.py
│   ├── schemas/           Pydantic request and response bodies, one file per area
│   ├── routers/           REST and WebSocket endpoints
│   └── services/          logic that is neither an endpoint nor a table
├── generate_cert.py       python -m server.generate_cert
├── run.py                 python -m server.run (HTTPS)
└── tests/

client/
├── app/                   desktop application: python -m client.app
│   ├── __main__.py
│   ├── core/              settings (QSettings) and the logged-in session
│   ├── models.py          server data as seen by the client
│   ├── api/               REST client and WebSocket notifications
│   ├── storage/           reading and writing documents, keys, signatures and shares
│   └── gui/
│       ├── windows/       login window and main window
│       ├── tabs/          the seven views of the main window
│       ├── widgets/       table, file picker, status labels
│       └── demo_data.py   sample data until the tabs load it from the server
├── demo.py                command-line demo: python -m client.demo
└── tests/

docs/                      reference of the crypto and storage modules
assumptions/               project assumptions (in Polish)
conftest.py                test fixtures shared by common/tests and client/tests
```

Every package imports the others by their full path (`common.crypto.sss`,
`server.app.core.config`), so run all commands from the repository root.
`server.app.models` and `server.app.schemas` re-export their classes, so
`from server.app.models import Group` works regardless of the file a class
lives in. Server logic that is neither an endpoint nor a table, such as the
WebSocket hub in `services/notifications.py`, belongs in `server/app/services/`.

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
python3 -m pytest common/tests client/tests -q
```

## Server

Run from the repository root using the virtual environment:

```sh
pip install -r server/requirements.txt
cp server/.env.example server/.env
```

Set `SSS_JWT_SECRET` (at least 32 characters) and `SSS_SEED_PASSWORD` in
`server/.env`. The server does not start without them.

### Running over HTTPS

Clients connect only over TLS and pin the server certificate instead of
trusting public certificate authorities. Generate the certificate once on the
computer that runs the server, passing every address the clients will use
(`localhost` and `127.0.0.1` are always included):

```sh
python3 -m server.generate_cert --host 192.168.1.100
python3 -m server.run
```

This creates `server/certs/server.crt` and `server/certs/server.key`, then
starts the server on `https://0.0.0.0:8000` (`SSS_HOST`, `SSS_PORT`). The
private key never leaves the server and `server/certs/` is ignored by git.
Give `server.crt` to the client application; a client with a different
certificate refuses to connect. The generator prints the certificate's
SHA-256 fingerprint so it can be compared on both sides. To change the
addresses, delete both files and generate them again; every client then
needs the new `server.crt`.

### Local development

```sh
uvicorn server.app.main:app --reload
```

This runs without TLS, so use it only on your own computer. The API
documentation is available at `http://127.0.0.1:8000/docs`.

### Accounts and API

On the first start the server creates `server/server.db` and the accounts
`maciej`, `piotr`, `mateusz` and `michal`, all with the password from
`SSS_SEED_PASSWORD`.

`POST /auth/login` returns a JWT valid for `SSS_JWT_EXPIRE_MINUTES` (60 by
default). Every other endpoint requires it in the `Authorization: Bearer`
header and responds with `401` when it is missing, invalid or expired. In
`/docs`, log in, copy `access_token` and paste it under "Authorize".
Implemented so far: login, `GET /me`, `GET /users`, proposing groups with
invitations (`POST /groups`, `GET /groups`, `GET /groups/{id}`, `accept`,
`decline`), and reading signing requests (`GET /sign-requests`,
`GET /sign-requests/{id}`, `reject`, `cancel`, `signature`). Creating the
group key and anything that sends a share are placeholders that return
`501 Not Implemented`.

Tables are created without migrations. After changing the tables in
`server/app/models/`, delete `server/server.db` before starting the server.

### Server tests

```sh
python3 -m pytest server/tests -q
```

The tests use a temporary database and do not need `server/.env`.

## Desktop application

Run from the repository root using the virtual environment:

```sh
pip install -r client/requirements.txt
python3 -m client.app
```

The login window asks for the server address (`host:port`, remembered between
runs), username and password. Logging in through the server is not
implemented yet: any credentials open the main window in demo mode with
sample groups, shares and signing requests. Buttons that need the server or
share files show "Jeszcze niezaimplementowane". The REST and WebSocket
clients in `client/app/api/` are placeholders. See
[Project structure](#project-structure) for the layout of `client/app`.
