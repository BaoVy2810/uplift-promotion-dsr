"""Guards for official, preregistered training runs."""

from __future__ import annotations

import subprocess
from pathlib import Path


def require_clean_commit(root: Path) -> str:
    """Return HEAD SHA and stop when the worktree still has uncommitted changes.

    An official run must be traceable to one commit. A dirty tree makes the
    recorded SHA describe a different snapshot than the code that trained.
    """
    root = Path(root)
    status = subprocess.check_output(
        ["git", "status", "--porcelain"], cwd=root, text=True
    )
    if status.strip():
        raise RuntimeError(
            "Official run stopped: git status is not clean. "
            "Commit the training code before starting, then rerun.\n"
            + status
        )
    return subprocess.check_output(
        ["git", "rev-parse", "HEAD"], cwd=root, text=True
    ).strip()
