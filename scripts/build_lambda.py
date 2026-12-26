"""Build the Lambda deployment package (build/lambda.zip).

Dependencies are resolved from pyproject.toml (core + the ``lambda`` extra) and
installed as Linux wheels for the Lambda runtime, so no Docker is needed. The zip is
reproducible: entries are sorted and timestamps fixed, so an unchanged build keeps
the same hash and Terraform does not redeploy it.

Usage:  python scripts/build_lambda.py [--python-version 3.13] [--arch arm64]
"""

from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
import tomllib
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BUILD_DIR = ROOT / "build"
PACKAGE_DIR = BUILD_DIR / "lambda"
ZIP_PATH = BUILD_DIR / "lambda.zip"

PLATFORMS = {"arm64": "aarch64-manylinux_2_28", "x86_64": "x86_64-manylinux_2_28"}
# Copied next to the package; the Lambda env vars point the app at them.
ASSETS = ("data", "skills")
PRUNE_DIRS = {"__pycache__", "tests", "test"}
FIXED_TIMESTAMP = (1980, 1, 1, 0, 0, 0)


def runtime_requirements() -> list[str]:
    project = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))["project"]
    return [*project["dependencies"], *project["optional-dependencies"]["lambda"]]


def install_dependencies(python_version: str, arch: str) -> None:
    requirements = BUILD_DIR / "lambda-requirements.txt"
    requirements.write_text("\n".join(runtime_requirements()) + "\n", encoding="utf-8")
    subprocess.run(
        [
            sys.executable, "-m", "uv", "pip", "install",
            "--target", str(PACKAGE_DIR),
            "--python-platform", PLATFORMS[arch],
            "--python-version", python_version,
            "--only-binary", ":all:",
            "--quiet",
            "-r", str(requirements),
        ],
        check=True,
    )  # fmt: skip


def copy_sources() -> None:
    shutil.copytree(
        ROOT / "src" / "konverge_agent",
        PACKAGE_DIR / "konverge_agent",
        ignore=shutil.ignore_patterns("__pycache__", "dashboard"),
    )
    for asset in ASSETS:
        shutil.copytree(ROOT / asset, PACKAGE_DIR / asset)


def prune() -> None:
    for path in sorted(PACKAGE_DIR.rglob("*"), reverse=True):
        if path.is_dir() and path.name in PRUNE_DIRS:
            shutil.rmtree(path, ignore_errors=True)
        elif path.suffix in {".pyc", ".pyo"}:
            path.unlink(missing_ok=True)


def write_zip() -> None:
    files = sorted(p for p in PACKAGE_DIR.rglob("*") if p.is_file())
    with zipfile.ZipFile(ZIP_PATH, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as zf:
        for path in files:
            info = zipfile.ZipInfo(path.relative_to(PACKAGE_DIR).as_posix(), FIXED_TIMESTAMP)
            info.external_attr = 0o644 << 16
            info.compress_type = zipfile.ZIP_DEFLATED
            zf.writestr(info, path.read_bytes())


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--python-version", default="3.13")
    parser.add_argument("--arch", choices=sorted(PLATFORMS), default="arm64")
    args = parser.parse_args()

    shutil.rmtree(PACKAGE_DIR, ignore_errors=True)
    PACKAGE_DIR.mkdir(parents=True)
    install_dependencies(args.python_version, args.arch)
    copy_sources()
    prune()
    write_zip()

    unzipped_mb = sum(p.stat().st_size for p in PACKAGE_DIR.rglob("*") if p.is_file()) / 1e6
    print(
        f"Built {ZIP_PATH.relative_to(ROOT)}: {ZIP_PATH.stat().st_size / 1e6:.1f} MB zipped, "
        f"{unzipped_mb:.1f} MB unzipped (Lambda limit 250 MB)"
    )


if __name__ == "__main__":
    main()
