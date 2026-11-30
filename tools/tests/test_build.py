from __future__ import annotations

import os
import zipfile

import pytest
from lib3mf_slicer_settings import is_slicer_project, read_mesh, read_print_settings
from lib3mf_slicer_settings.testing import box, creality_project, creality_settings, plain_3mf, settings_json
from plumbum.path.local import LocalPath

from ogbuild.build import State, build, fingerprint, install_3mf, print_settings_done, state, write_stamp
from ogbuild.parts import load_parts

from .conftest import MINI_PARTS, REAL_ROOT, needs_openscad

SLICER_TRANSFORM = "1 0 0 0 1 0 0 0 1 100 100 2"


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


def test_fingerprint_follows_print_table(mini: LocalPath) -> None:
    part = load_parts(mini)["cube_settings"]
    first = fingerprint(part)
    (mini / "parts.toml").write(
        MINI_PARTS.replace('sparse_infill_density = "40%"', 'sparse_infill_density = "45%"'),
        encoding="utf-8",
    )
    assert fingerprint(load_parts(mini)["cube_settings"]) != first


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


# ---------------------------------------------------------------- print settings


def slicer_project(path: LocalPath) -> LocalPath:
    path.dirname.mkdir()
    creality_project(
        path, [(box((-2, -2.5, -2), (2, 2.5, 2)), SLICER_TRANSFORM)], settings=settings_json(creality_settings())
    )
    return path


def new_mesh_3mf(mini: LocalPath, name: str) -> LocalPath:
    new_3mf = mini / ".task" / "og" / "new" / f"{name}.3mf"
    new_3mf.dirname.mkdir()
    plain_3mf(new_3mf, box((0, 0, 0), (4, 4, 4)))
    return new_3mf


def test_install_3mf_applies_computes_the_print_table_and_keeps_the_rest(mini: LocalPath) -> None:
    part = load_parts(mini)["cube_settings"]
    dst = slicer_project(mini / "final" / "cube_settings.3mf")
    done = install_3mf(part, new_mesh_3mf(mini, "cube_settings"), dst)

    assert done == [
        "updated the mesh inside slicer project final/cube_settings.3mf, settings kept",
        "applied print settings to final/cube_settings.3mf: wall_loops 2 -> 3,"
        " sparse_infill_density 15% -> 40%, fan_max_speed 90 -> 25",
    ]
    settings = read_print_settings(dst)
    assert settings["wall_loops"] == "3"
    assert settings["sparse_infill_density"] == "40%"
    assert settings["fan_max_speed"] == ["25"]  # a one-entry list: the project's one extruder
    assert settings["different_settings_to_system"] == [  # marked changed from the preset
        "skirt_loops;sparse_infill_pattern;wall_loops;sparse_infill_density",
        "fan_max_speed",
        "",
    ]
    assert settings["layer_height"] == "0.28"  # entries the table doesn't set: untouched
    assert settings["sparse_infill_pattern"] == "cubic"

    done = install_3mf(part, new_mesh_3mf(mini, "cube_settings"), dst)  # again: nothing changes
    assert done[1] == "print settings of final/cube_settings.3mf: already applied"
    assert read_print_settings(dst) == settings


def test_install_3mf_warns_for_a_plain_3mf_destination(mini: LocalPath) -> None:
    settings = load_parts(mini)["cube_settings"]
    plain = mini / "final" / "cube_settings.3mf"
    plain.dirname.mkdir()
    done = install_3mf(settings, new_mesh_3mf(mini, "cube_settings"), plain)
    assert done == [
        "wrote final/cube_settings.3mf",
        "warning: final/cube_settings.3mf: is a plain 3MF, not a slicer project, so the print"
        " settings were not applied; open it in the slicer and save it once, then run"
        " `og print-settings cube_settings`",
    ]
    assert not is_slicer_project(plain)

    no_settings = load_parts(mini)["cube"]  # no print table: no warning
    assert install_3mf(no_settings, new_mesh_3mf(mini, "cube"), mini / "out" / "cube.3mf") == [
        "wrote out/cube.3mf"
    ]


def test_print_settings_done_explains_what_is_missing(mini: LocalPath) -> None:
    part = load_parts(mini)["cube_settings"]
    assert print_settings_done(part, mini / "final" / "cube_settings.3mf") == (
        "final/cube_settings.3mf: no 3MF yet, run `og build cube_settings` first"
    )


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


@needs_openscad
def test_build_applies_the_print_table(mini: LocalPath) -> None:
    part = load_parts(mini)["cube_settings"]
    done = build(part)
    # Both destinations were plain OpenSCAD 3MFs: written, and warned about the print settings.
    assert sum(line.startswith("warning:") for line in done) == 2

    assert part.copy_threemf is not None
    slicer_project(part.copy_threemf)  # the user saves the copy once from the slicer

    done = build(part, force=True)  # OpenSCAD reruns, then the mesh swap and the print settings

    assert "updated the mesh inside slicer project final/cube_settings.3mf, settings kept" in done
    assert (
        "applied print settings to final/cube_settings.3mf: wall_loops 2 -> 3,"
        " sparse_infill_density 15% -> 40%, fan_max_speed 90 -> 25"
    ) in done
    settings = read_print_settings(part.copy_threemf)
    assert settings["wall_loops"] == "3"
    assert settings["sparse_infill_density"] == "40%"
    assert settings["fan_max_speed"] == ["25"]
    assert build(part) == ["up to date"]


def test_hanger_project_round_trips_the_print_settings(tmp: LocalPath) -> None:
    """The real slicer project of the repo: apply the hanger's table, read the values back."""
    src = REAL_ROOT / "Cubicle Hanger" / "cubicle_hanger_print.3mf"
    if not src.exists():
        pytest.skip("no hanger project on disk yet")
    dst = tmp / "hanger.3mf"
    src.copy(dst)
    done = print_settings_done(load_parts(REAL_ROOT)["cubicle_hanger_print"], dst)
    assert not done.startswith("warning:"), done
    settings = read_print_settings(dst)
    assert (settings["wall_loops"], settings["sparse_infill_density"], settings["layer_height"]) == (
        "5",
        "40%",
        "0.2",
    )
    for key, value in [("outer_wall_speed", "100"), ("inner_wall_speed", "100"), ("fan_max_speed", "50")]:
        stored = settings[key]
        assert isinstance(stored, list) and all(entry == value for entry in stored)
    assert settings["print_settings_id"] == "0.28mm Standard @Creality K2 0.4 nozzle"  # the preset stays
