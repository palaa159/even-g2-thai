#!/usr/bin/env python3
"""Serve the local EvenHub display benchmark with a pinned browser SDK."""
import argparse
import base64
from functools import partial
import hashlib
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import io
from pathlib import Path
import shutil
import tarfile
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / "tools/g2_display_bench"
SDK_URL = "https://registry.npmjs.org/@evenrealities/even_hub_sdk/-/even_hub_sdk-0.0.16.tgz"
SDK_INTEGRITY = "8/qMR4W3vna6xAM5/dFDmKoTR98D7Vo3TDBrtS0JgdUSvBVyAnUXuhODI3H587fI2TfLbp4T+FNT3EdkB3+Big=="
LIMIT = 1024 * 1024


def prepare(site):
    cache = ROOT / ".cache/even-hub-sdk-0.0.16.tgz"
    if cache.exists():
        package = cache.read_bytes()
    else:
        with urlopen(SDK_URL, timeout=20) as response:
            package = response.read(LIMIT + 1)
    digest = base64.b64encode(hashlib.sha512(package).digest()).decode("ascii")
    if len(package) > LIMIT or digest != SDK_INTEGRITY:
        raise ValueError("EvenHub SDK archive does not match its pin")
    if not cache.exists():
        cache.parent.mkdir(parents=True, exist_ok=True)
        cache.write_bytes(package)
    with tarfile.open(fileobj=io.BytesIO(package), mode="r:gz") as archive:
        member = archive.getmember("package/dist/index.js")
        if not member.isfile() or member.size > LIMIT:
            raise ValueError("Unexpected EvenHub SDK module")
        with archive.extractfile(member) as handle:
            sdk = handle.read()
    site.mkdir(parents=True, exist_ok=True)
    for name in ("index.html", "app.mjs", "bench.mjs"):
        shutil.copyfile(APP / name, site / name)
    (site / "sdk.mjs").write_bytes(sdk)


class StaticApp(SimpleHTTPRequestHandler):
    extensions_map = {**SimpleHTTPRequestHandler.extensions_map, ".mjs": "text/javascript"}

    def end_headers(self):
        self.send_header("Cache-Control", "no-store")
        super().end_headers()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bind", default="127.0.0.1", help="IP to listen on, use the LAN IP for a phone")
    parser.add_argument("--port", type=int, default=8766)
    parser.add_argument("--prepare-only", action="store_true")
    args = parser.parse_args()
    site = ROOT / "build/g2-display-bench"
    prepare(site)
    if args.prepare_only:
        print(f"Prepared {site}")
        return
    handler = partial(StaticApp, directory=site)
    with ThreadingHTTPServer((args.bind, args.port), handler) as server:
        print(f"G2 display timing at http://{args.bind}:{server.server_port}", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()
