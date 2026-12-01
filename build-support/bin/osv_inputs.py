#!/usr/bin/env python3
# Copyright 2026 Tague Griffith
# Licensed under the Apache License, Version 2.0 (see LICENSE).

"""Write the pinned-requirements files that the OSV scan (`.github/workflows/osv.yml`) reads.

osv-scanner cannot read Pants (pex) lockfiles, so this flattens each one into a
`requirements-<resolve>.txt` of exact `name==version` lines: the versions that actually install,
with no ranges for the scanner to guess at. It also writes `requirements-pyrefly.txt`, one
`pyrefly==X` line per Pyrefly release the plugin supports (pinned minus denylisted), since those are
the binaries the plugin downloads and runs on users' machines. Pyrefly is published on PyPI, so its
advisories are in OSV's PyPI ecosystem like any other package's.

Every `*.lock` in `build-support/lockfiles` is flattened, so a new resolve is scanned without
changing the workflow.

Usage (run directly; pure stdlib, no Pants required):

    python3 build-support/bin/osv_inputs.py OUT_DIR

Exits 1 with a single `error: ...` line if a lockfile can't be read or locks nothing.
"""

from __future__ import annotations

import argparse
import json
import sys
from collections.abc import Iterable
from pathlib import Path

import generate_known_versions as gkv

_LOCKFILES = gkv.REPO_ROOT / "build-support" / "lockfiles"


class InputsError(Exception):
    """An expected failure, reported as one `error: ...` line."""


def pinned_requirements(lockfile_text: str, source: str) -> list[str]:
    """Return sorted, de-duplicated `name==version` lines for every locked requirement.

    A pex lockfile is JSON preceded by a `//` comment header (Pants' metadata block).
    """
    body = "\n".join(line for line in lockfile_text.splitlines() if not line.startswith("//"))
    try:
        data = json.loads(body)
        pins = {
            f"{req['project_name']}=={req['version']}"
            for resolve in data["locked_resolves"]
            for req in resolve["locked_requirements"]
        }
    except (json.JSONDecodeError, KeyError, TypeError) as error:
        raise InputsError(
            f"{source}: not a pex lockfile ({type(error).__name__}: {error})"
        ) from None
    if not pins:
        raise InputsError(f"{source}: locks no requirements")
    return sorted(pins)


def pyrefly_requirements(versions: Iterable[str]) -> list[str]:
    return [f"pyrefly=={version}" for version in versions]


def supported_pyrefly_versions(subsystems: Path) -> list[str]:
    """The Pyrefly releases the plugin supports: pinned minus denylisted, newest first."""
    return gkv.supported_versions(gkv.parse_plugin_config(subsystems.read_text(), str(subsystems)))


def write_inputs(out_dir: Path, lockfiles_dir: Path, pyrefly_versions: list[str]) -> list[Path]:
    """Write one requirements file per lockfile plus the Pyrefly pins; return the paths written."""
    lockfiles = sorted(lockfiles_dir.glob("*.lock"))
    if not lockfiles:
        raise InputsError(f"{lockfiles_dir}: no *.lock files")
    if not pyrefly_versions:
        raise InputsError("no supported Pyrefly versions")
    outputs = {
        f"requirements-{lockfile.stem}.txt": pinned_requirements(
            lockfile.read_text(), str(lockfile)
        )
        for lockfile in lockfiles
    }
    outputs["requirements-pyrefly.txt"] = pyrefly_requirements(pyrefly_versions)
    out_dir.mkdir(parents=True, exist_ok=True)
    written = []
    for name, lines in outputs.items():
        path = out_dir / name
        path.write_text("".join(f"{line}\n" for line in lines))
        written.append(path)
    return written


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("out_dir", type=Path, help="Directory to write the requirements files to.")
    parser.add_argument("--lockfiles", type=Path, default=_LOCKFILES, help=argparse.SUPPRESS)
    parser.add_argument(
        "--subsystems", type=Path, default=gkv.DEFAULT_SUBSYSTEMS, help=argparse.SUPPRESS
    )
    args = parser.parse_args(argv)
    try:
        versions = supported_pyrefly_versions(args.subsystems)
        for path in write_inputs(args.out_dir, args.lockfiles, versions):
            print(f"{path}: {len(path.read_text().splitlines())} packages")
    except (InputsError, gkv.GeneratorError, OSError) as error:
        print("error: " + " ".join(str(error).splitlines()), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
