"""Run the Python tests, then the panel's tests and build. The first failure is the exit code."""

import shutil
import subprocess
import sys
from pathlib import Path


def main(run=subprocess.run, root: Path = Path(__file__).resolve().parent.parent, which=shutil.which) -> int:
    code = run([sys.executable, "-m", "pytest", "-q"], cwd=root).returncode
    panel = root / "panel"
    if code != 0 or not (panel / "package.json").exists():
        return code

    npm = which("npm")
    missing = []
    if not (panel / "node_modules").exists():
        missing.append("panel/node_modules")
    if npm is None:
        missing.append("npm on PATH")
    if missing:
        print(f"panel: missing {' and '.join(missing)} (install Node.js, then run npm ci in panel/)")
        return 1

    for args in (["test"], ["run", "build"]):
        code = run([npm, "--prefix", "panel", *args], cwd=root).returncode
        if code != 0:
            return code
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
