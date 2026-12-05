"""Start the selected project command with the QA virtual environment."""

import os
from pathlib import Path
import sys


def main():
    project = Path(__file__).resolve().parents[2]
    python = project.parent / ".venv311" / "bin" / "python"
    if not python.is_file():
        python = project / ".venv" / "bin" / "python"
    if not python.is_file():
        raise SystemExit("Set up the Python 3.11 virtual environment using the project README.")

    script, *args = sys.argv[1:]
    os.chdir(project)
    os.execv(str(python), [str(python), script, *args])


if __name__ == "__main__":
    main()
