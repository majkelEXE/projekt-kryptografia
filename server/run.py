"""Start the server over HTTPS: python -m server.run"""

import sys

import uvicorn

from server.app.core.config import settings


def main() -> int:
    missing = [path for path in (settings.tls_certfile, settings.tls_keyfile) if not path.is_file()]
    if missing:
        print(
            f"Missing {', '.join(map(str, missing))}.\n"
            "Generate them with: python -m server.generate_cert --host <server IP address>",
            file=sys.stderr,
        )
        return 1

    uvicorn.run(
        "server.app.main:app",
        host=settings.host,
        port=settings.port,
        ssl_certfile=settings.tls_certfile,
        ssl_keyfile=settings.tls_keyfile,
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
