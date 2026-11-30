from __future__ import annotations

import shutil

import pytest
from plumbum import local
from plumbum.path.local import LocalPath

from ogbuild.parts import find_root

REAL_ROOT = find_root(local.path(__file__).dirname)

needs_openscad = pytest.mark.skipif(shutil.which("openscad") is None, reason="openscad not installed")


@pytest.fixture
def tmp(tmp_path: object) -> LocalPath:
    return local.path(str(tmp_path))


MINI_PARTS = """
[groups.things]
scad_dir = "src"
libs = ["src/lib/*.scad"]
out = "out/{name}"
copy = "final/{name}"
preview = "previews/{name}.png"

[parts.cube]
group = "things"
scad = "box.scad"
desc = "a box"
params = { size = 4, label = "a \\"quoted\\" name", solid = true }

[parts.cube_settings]
extends = "cube"
desc = "a box with slicer print settings"
print = { wall_loops = 3, sparse_infill_density = "40%", fan_max_speed = [25] }

[parts.cube_big]
extends = "cube"
desc = "a bigger box"
params = { size = 9 }
"""

BOX_SCAD = """
include <lib/common.scad>
size = 1;
label = "";
solid = false;
cube([size, size + extra, size]);
"""


@pytest.fixture
def mini(tmp: LocalPath) -> LocalPath:
    """A small project: parts.toml + a .scad with a library + tools/preview.scad."""
    (tmp / "parts.toml").write(MINI_PARTS, encoding="utf-8")
    (tmp / "src" / "lib").mkdir()
    (tmp / "src" / "box.scad").write(BOX_SCAD, encoding="utf-8")
    (tmp / "src" / "lib" / "common.scad").write("extra = 1;\n", encoding="utf-8")
    (tmp / "tools").mkdir()
    (REAL_ROOT / "tools" / "preview.scad").copy(tmp / "tools" / "preview.scad")
    return tmp
