"""Install the verified cron runner in the optional Linux Docker build target."""
import hashlib
import ssl
import sys
from pathlib import Path
from urllib.request import urlopen


VERSION = "v0.2.51"
BINARY_DIGESTS = {
    "amd64": "cc232108374e8e2b537045f2d5eaa1229f619db314c3ba6a14d38b35dc0aa123",
    "arm64": "4ae22576a78223d8ccdf5f3b3660a5cbb5288416bf0ca96afc4a36d195932b94",
}
LICENSE_DIGEST = "f61b5a0800deae2cca667eaf6429e92613db156226eaa7cdb139dbc803001ae3"


def install(url, digest, target, mode, context):
    with urlopen(url, context=context, timeout=60) as response:
        data = response.read()
    if hashlib.sha256(data).hexdigest() != digest:
        raise RuntimeError("Supercronic release checksum verification failed")
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(data)
    target.chmod(mode)


if __name__ == "__main__":
    architecture = sys.argv[1]
    if architecture not in BINARY_DIGESTS:
        raise SystemExit("The cron build target supports Linux amd64 and arm64")

    custom_ca = Path("/run/secrets/pip-ca.pem")
    context = ssl.create_default_context(cafile=custom_ca if custom_ca.is_file() else None)
    install(f"https://github.com/aptible/supercronic/releases/download/{VERSION}/supercronic-linux-{architecture}",
            BINARY_DIGESTS[architecture], Path("/usr/local/bin/supercronic"), 0o755, context)
    install(f"https://raw.githubusercontent.com/aptible/supercronic/{VERSION}/LICENSE.md",
            LICENSE_DIGEST, Path("/usr/local/share/doc/supercronic/LICENSE"), 0o644, context)
