from __future__ import annotations

import subprocess
from pathlib import Path

import pytest


PROJECT_ROOT = Path(__file__).resolve().parents[1]


@pytest.mark.parametrize(
    "repository_path",
    [
        "tools/validation/mnq_5m_checkpoint_verify.py",
        "tools/validation/mnq_5m_acquisition.py",
        "tools/validation/ninjatrader/ExportMnq5mCohortSource.cs",
        "validation/mnq_5m_multiwindow/schemas/provenance.schema.json",
        (
            "docs/superpowers/specs/"
            "2026-09-16-mnq-5m-official-inventory-scanner-design.md"
        ),
    ],
)
def test_identity_sensitive_paths_preserve_committed_bytes(
    repository_path: str,
) -> None:
    completed = subprocess.run(
        [
            "git",
            "-C",
            str(PROJECT_ROOT),
            "check-attr",
            "text",
            "--",
            repository_path,
        ],
        check=True,
        capture_output=True,
        text=True,
        encoding="utf-8",
    )

    # The independent publication preserves mixed historical line endings.
    # LF conversion would change the recorded bytes for the scanner design.
    assert completed.stdout.strip() == f"{repository_path}: text: unset"
    committed = subprocess.check_output(
        ["git", "-C", str(PROJECT_ROOT), "show", f"HEAD:{repository_path}"]
    )
    assert (PROJECT_ROOT / repository_path).read_bytes() == committed
