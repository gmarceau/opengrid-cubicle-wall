from __future__ import annotations

import os
import zipfile

from lib3mf_slicer_settings import is_slicer_project, read_mesh
from lib3mf_slicer_settings.testing import box, creality_project
from plumbum.path.local import LocalPath

from ogbuild.build import State, build, fingerprint, state, write_stamp
from ogbuild.parts import load_parts

from .conftest import needs_openscad


def test_fingerprint_follows_content_not_timestamps(mini: LocalPath) -> None:
    part = load_parts(mini)["cube"]
    first = fingerprint(part)
    os.utime(str(part.scad), (0, 0))
    assert fingerprint(part) == first

    lib = mini / "src" / "lib" / "common.scad"
    lib.write("extra = 2;\n", encoding="utf-8")
    assert fingerprint(part) != first


def test_fingerprint_follows_params(mini: LocalPath) -> None:
    parts = load_parts(mini)
    assert fingerprint(parts["cube"]) != fingerprint(parts["cube_big"])


def test_state(mini: LocalPath) -> None:
    part = load_parts(mini)["cube"]
    assert state(part) is State.STALE
    for path in [part.stl, part.threemf, part.copy_stl, part.copy_threemf]:
        assert path is not None
        path.dirname.mkdir()
        path.write(b"x", mode="wb")
    assert state(part) is State.STALE  # no stamp yet
    write_stamp(part)
    assert state(part) is State.PREVIEW_MISSING
    part.preview.dirname.mkdir()
    part.preview.write(b"x", mode="wb")
    assert state(part) is State.UP_TO_DATE
    part.copy_threemf.delete()  # type: ignore[union-attr]
    assert state(part) is State.STALE


@needs_openscad
def test_build_end_to_end(mini: LocalPath) -> None:
    part = load_parts(mini)["cube"]
    done = build(part)
    assert done == [
        "wrote out/cube.stl",
        "wrote out/cube.3mf",
        "wrote final/cube.stl",
        "wrote final/cube.3mf",
        "rendered previews/cube.png",
    ]
    for path in [part.stl, part.threemf, part.copy_stl, part.copy_threemf, part.preview]:
        assert path is not None and path.exists(), path
    assert read_mesh(part.stl).size() == (4, 5, 4)  # size=4, extra=1 from the library
    assert read_mesh(part.threemf).size() == (4, 5, 4)
    assert build(part) == ["up to date"]

    part.preview.delete()
    assert build(part) == ["rendered previews/cube.png"]

    assert "rendered previews/cube.png" in build(part, force=True)


@needs_openscad
def test_build_updates_mesh_inside_slicer_project(mini: LocalPath) -> None:
    part = load_parts(mini)["cube"]
    build(part)
    # The user opens final/cube.3mf in the slicer and saves it with settings.
    assert part.copy_threemf is not None
    creality_project(part.copy_threemf, [(box((-2, -2.5, -2), (2, 2.5, 2)), "1 0 0 0 1 0 0 0 1 100 100 2")])
    (mini / "src" / "lib" / "common.scad").write("extra = 3;\n", encoding="utf-8")

    done = build(part)

    assert "updated the mesh inside slicer project final/cube.3mf, settings kept" in done
    assert is_slicer_project(part.copy_threemf)
    with zipfile.ZipFile(str(part.copy_threemf)) as z:
        assert z.read("Metadata/project_settings.config") == b'{"layer_height": "0.2", "wall_loops": "5"}'
        model = z.read("3D/Objects/object_1.model").decode()
    assert model.count("<vertex ") == len(read_mesh(part.stl).vertices)
    assert read_mesh(part.threemf).size() == (4, 7, 4)  # the plain one was simply rewritten
