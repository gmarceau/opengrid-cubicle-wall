"""The repository is public: committed 3MFs must not carry local paths (slicers store them)."""

from __future__ import annotations

import pytest
from lib3mf_slicer_settings import private_paths
from plumbum import local

from .conftest import REAL_ROOT

pytestmark = pytest.mark.skipif(not (REAL_ROOT / ".git").exists(), reason="not a git repository")


def test_committed_3mfs_have_no_local_paths() -> None:
    listed = local["git"]["-C", REAL_ROOT, "ls-files", "-z", "--", "*.3mf"]()
    problems = [
        f"{name}: {found.entry}: {found.path}"
        for name in listed.split("\0")
        if name and (REAL_ROOT / name).exists()
        for found in private_paths(REAL_ROOT / name)
    ]
    assert not problems, "run `task scrub`:\n" + "\n".join(problems)
