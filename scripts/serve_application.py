"""Run unmodified upstream code against a caller-owned isolated database."""
import argparse
import json
import os
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from qa_support import import_application, sha256


def make_app():
    application = import_application()
    from flask import send_from_directory
    assets = ROOT / "assets"
    manifest = json.loads((assets / "manifest.json").read_text())
    for name, info in manifest.items():
        if sha256(assets / name) != info["sha256"]:
            raise RuntimeError(f"Asset checksum mismatch: {name}")

    @application.route("/__qa_assets/<path:name>")
    def local_asset(name):
        return send_from_directory(assets, name)

    @application.after_request
    def cache_cdn_urls(response):
        if response.mimetype == "text/html" and response.status_code == 200:
            response.direct_passthrough = False
            html = response.get_data(as_text=True)
            for name, info in manifest.items():
                html = html.replace(info["url"], f"/__qa_assets/{name}")
            response.set_data(html)
        return response
    return application


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=5055)
    parser.add_argument("--database-dir", type=Path, required=True)
    args = parser.parse_args()
    args.database_dir.mkdir(parents=True, exist_ok=True)
    os.chdir(args.database_dir)
    from werkzeug.serving import run_simple
    run_simple("127.0.0.1", args.port, make_app(), use_reloader=False, use_debugger=False)
