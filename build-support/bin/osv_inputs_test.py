# Copyright 2026 Tague Griffith
# Licensed under the Apache License, Version 2.0 (see LICENSE).

from __future__ import annotations

import json
from pathlib import Path

import pytest

import osv_inputs


def _lockfile(*resolves: list[tuple[str, str]]) -> str:
    body = {
        "locked_resolves": [
            {"locked_requirements": [{"project_name": n, "version": v} for n, v in resolve]}
            for resolve in resolves
        ]
    }
    return "// header\n// --- BEGIN PANTS LOCKFILE METADATA ---\n" + json.dumps(body, indent=2)


def test_pins_are_sorted_and_deduplicated_across_resolves() -> None:
    text = _lockfile([("urllib3", "2.5.0"), ("idna", "3.10")], [("idna", "3.10")])
    assert osv_inputs.pinned_requirements(text, "x.lock") == ["idna==3.10", "urllib3==2.5.0"]


@pytest.mark.parametrize(
    "text",
    [
        "// only a header\n",
        "// h\n{}",
        '// h\n{"locked_resolves": [{"locked_requirements": [{}]}]}',
    ],
)
def test_malformed_lockfile_is_an_error(text: str) -> None:
    with pytest.raises(osv_inputs.InputsError, match=r"^x\.lock: not a pex lockfile"):
        osv_inputs.pinned_requirements(text, "x.lock")


def test_empty_lockfile_is_an_error() -> None:
    with pytest.raises(osv_inputs.InputsError, match="locks no requirements"):
        osv_inputs.pinned_requirements(_lockfile([]), "x.lock")


def test_writes_one_file_per_lockfile_plus_pyrefly(tmp_path: Path) -> None:
    lockfiles = tmp_path / "lockfiles"
    lockfiles.mkdir()
    (lockfiles / "tools.lock").write_text(_lockfile([("ruff", "0.17.3")]))
    (lockfiles / "app.lock").write_text(_lockfile([("typing-extensions", "4.15.0")]))
    (lockfiles / "README").write_text("not a lockfile")
    out = tmp_path / "out"

    written = osv_inputs.write_inputs(out, lockfiles, ["1.5.1", "1.4.0"])

    assert [p.name for p in written] == [
        "requirements-app.txt",
        "requirements-tools.txt",
        "requirements-pyrefly.txt",
    ]
    assert (out / "requirements-tools.txt").read_text() == "ruff==0.17.3\n"
    assert (out / "requirements-pyrefly.txt").read_text() == "pyrefly==1.5.1\npyrefly==1.4.0\n"


def test_no_lockfiles_is_an_error(tmp_path: Path) -> None:
    with pytest.raises(osv_inputs.InputsError, match=r"no \*\.lock files"):
        osv_inputs.write_inputs(tmp_path / "out", tmp_path, ["1.5.1"])


def test_no_pyrefly_versions_is_an_error(tmp_path: Path) -> None:
    (tmp_path / "a.lock").write_text(_lockfile([("idna", "3.10")]))
    with pytest.raises(osv_inputs.InputsError, match="no supported Pyrefly versions"):
        osv_inputs.write_inputs(tmp_path / "out", tmp_path, [])


def test_main_reports_one_error_line(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setattr(osv_inputs, "supported_pyrefly_versions", lambda _: ["1.5.1"])
    (tmp_path / "bad.lock").write_text("// h\n[]")
    assert osv_inputs.main([str(tmp_path / "out"), "--lockfiles", str(tmp_path)]) == 1
    assert capsys.readouterr().err == "error: " + str(tmp_path / "bad.lock") + (
        ": not a pex lockfile (TypeError: list indices must be integers or slices, not str)\n"
    )
