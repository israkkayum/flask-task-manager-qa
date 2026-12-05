"""Test infrastructure only. Never replaces the application's business logic."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parent
META = json.loads((ROOT / "application.json").read_text())


def source_dir():
    configured = os.environ.get("SQA_APP_DIR")
    candidates = [Path(configured)] if configured else [ROOT / ".application", ROOT / META["source_directory"]]
    for path in candidates:
        if (path / "services.py").exists():
            path = path.resolve()
            commit = subprocess.check_output(["git", "-C", str(path), "rev-parse", "HEAD"], text=True).strip()
            if commit != META["commit"]:
                raise RuntimeError(f"Application commit differs: {commit}")
            dirty = subprocess.check_output(["git", "-C", str(path), "status", "--porcelain", "--untracked-files=no"], text=True)
            if dirty.strip():
                raise RuntimeError("Tracked upstream application files have been modified")
            return path
    raise RuntimeError("Run python scripts/setup_application.py first")


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def import_application():
    sys.path.insert(0, str(source_dir()))
    import app
    return app.create_app()
