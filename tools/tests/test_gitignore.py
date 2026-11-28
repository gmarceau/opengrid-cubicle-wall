"""Keeps .gitignore in step with parts.toml: generated outputs are ignored, slicer projects are not."""

from __future__ import annotations

import pytest
from lib3mf_slicer_settings import is_slicer_project
from plumbum import local
from plumbum.path.local import LocalPath

from ogbuild.parts import load_parts

from .conftest import REAL_ROOT

pytestmark = pytest.mark.skipif(not (REAL_ROOT / ".git").exists(), reason="not a git repository")


def ignored(path: LocalPath) -> bool:
    code, _, _ = local["git"]["-C", REAL_ROOT, "check-ignore", "-q", "--no-index", path.relative_to(REAL_ROOT)].run(
        retcode=(0, 1)
    )
    return code == 0


def test_generated_outputs_are_ignored_but_slicer_projects_are_kept() -> None:
    problems = []
    for part in load_parts(REAL_ROOT).values():
        outputs = [part.stl, part.threemf, part.copy_stl, part.copy_threemf, part.preview]
        for path in [p for p in outputs if p is not None]:
            keep = path.suffix == ".3mf" and is_slicer_project(path)
            if keep and ignored(path):
                problems.append(f"slicer project is ignored, add `!/{part.rel(path)}`: {part.name}")
            if not keep and not ignored(path):
                problems.append(f"generated file is not ignored: {part.rel(path)}")
    assert not problems, "\n".join(problems)


def test_build_inputs_are_tracked() -> None:
    for part in load_parts(REAL_ROOT).values():
        for path in [part.scad, *part.lib_files()]:
            assert not ignored(path), f"{part.name}: input {part.rel(path)} is ignored"
    for name in ("parts.toml", "Taskfile.yml", "tools/preview.scad", "tools/pyproject.toml", "tools/uv.lock"):
        assert not ignored(REAL_ROOT / name), name
