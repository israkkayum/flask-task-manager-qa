"""Fetch the exact existing application and cache its unchanged CDN assets."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from qa_support import META, source_dir

ASSETS = {
    "bootstrap.min.css": "https://cdn.jsdelivr.net/npm/bootstrap@5.3.0/dist/css/bootstrap.min.css",
    "bootstrap.bundle.min.js": "https://cdn.jsdelivr.net/npm/bootstrap@5.3.0/dist/js/bootstrap.bundle.min.js",
    "bootstrap-icons.css": "https://cdn.jsdelivr.net/npm/bootstrap-icons@1.10.5/font/bootstrap-icons.css",
    "fonts/bootstrap-icons.woff2": "https://cdn.jsdelivr.net/npm/bootstrap-icons@1.10.5/font/fonts/bootstrap-icons.woff2",
    "fonts/bootstrap-icons.woff": "https://cdn.jsdelivr.net/npm/bootstrap-icons@1.10.5/font/fonts/bootstrap-icons.woff",
}


def main():
    try:
        source = source_dir()
    except RuntimeError:
        source = ROOT / ".application"
        if source.exists():
            raise RuntimeError("Existing checkout is invalid; inspect it before retrying")
        subprocess.run(["git", "clone", META["repository"], str(source)], check=True)
        subprocess.run(["git", "-C", str(source), "checkout", "--detach", META["commit"]], check=True)
    assets = ROOT / "assets"
    manifest = {}
    for name, url in ASSETS.items():
        target = assets / name
        target.parent.mkdir(parents=True, exist_ok=True)
        if not target.exists():
            with urlopen(url, timeout=60) as response:
                target.write_bytes(response.read())
        manifest[name] = {"url": url, "sha256": hashlib.sha256(target.read_bytes()).hexdigest()}
    (assets / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    print(f"Verified source: {source}\nPinned commit: {META['commit']}\nOffline browser assets ready.")


if __name__ == "__main__":
    main()
