"""Builds one part: OpenSCAD -> STL + 3MF (+ copies) + preview PNG, only when out of date."""

from __future__ import annotations

import hashlib
import json
from enum import Enum

from lib3mf_slicer_settings import put_3mf
from plumbum import local
from plumbum.path.local import LocalPath

from .parts import Part, read_bytes, read_text, scad_value

OPENSCAD = "openscad"
# Bump to force every part to rebuild once (e.g. after changing how parts are exported).
STAMP_FORMAT = "og-1"
STATE_DIR = ".task/og"
PREVIEW_SCAD = "tools/preview.scad"
PREVIEW_SIZE = "800,600"


class State(Enum):
    UP_TO_DATE = "up to date"
    PREVIEW_MISSING = "preview missing"
    STALE = "out of date"


def fingerprint(part: Part) -> str:
    """Hash of everything a part's mesh depends on: its .scad, libraries, parameters, outputs."""
    h = hashlib.sha256()

    def add(data: bytes | str) -> None:
        raw = data.encode("utf-8") if isinstance(data, str) else data
        h.update(len(raw).to_bytes(8, "little"))
        h.update(raw)

    add(STAMP_FORMAT)
    for path in [part.scad, *part.lib_files()]:
        add(part.rel(path))
        add(read_bytes(path))
    add(json.dumps(part.params, sort_keys=True))
    add(json.dumps([part.rel(part.out), None if part.copy is None else part.rel(part.copy)]))
    return h.hexdigest()


def stamp_path(part: Part) -> LocalPath:
    return part.root / STATE_DIR / f"{part.name}.json"


def mesh_outputs(part: Part) -> list[LocalPath]:
    return [p for p in [part.stl, part.threemf, part.copy_stl, part.copy_threemf] if p is not None]


def state(part: Part) -> State:
    stamp = stamp_path(part)
    stamped = stamp.exists() and json.loads(read_text(stamp)).get("fingerprint") == fingerprint(part)
    if not stamped or not all(p.exists() for p in mesh_outputs(part)):
        return State.STALE
    if not part.preview.exists():
        return State.PREVIEW_MISSING
    return State.UP_TO_DATE


def export_meshes(part: Part) -> list[str]:
    """Runs OpenSCAD and installs the STL and 3MF outputs. Returns what was done."""
    new_3mf = part.root / STATE_DIR / "new" / f"{part.name}.3mf"
    for folder in {part.out.dirname, new_3mf.dirname}:
        folder.mkdir()
    local[OPENSCAD][
        "--backend=manifold", "-q", "-o", part.stl, "-o", new_3mf, *part.defines(), part.scad
    ].run_fg()
    done = [f"wrote {part.rel(part.stl)}", install_3mf(part, new_3mf, part.threemf)]
    if part.copy is not None and part.copy_stl is not None and part.copy_threemf is not None:
        part.copy.dirname.mkdir()
        part.stl.copy(part.copy_stl, override=True)
        done += [
            f"wrote {part.rel(part.copy_stl)}",
            install_3mf(part, new_3mf, part.copy_threemf),
        ]
    new_3mf.delete()
    return done


def install_3mf(part: Part, new_3mf: LocalPath, dst: LocalPath) -> str:
    """Puts the freshly generated 3MF at dst, worded for the done list: a fresh copy is simply
    written; a slicer project keeps its settings (its mesh swapped in place)."""
    report = put_3mf(new_3mf, dst)
    rel = part.rel(dst)
    if report is None:
        return f"wrote {rel}"
    note = " (per-triangle painting was dropped)" if report.dropped_paint else ""
    return f"updated the mesh inside slicer project {rel}, settings kept{note}"


def render_preview(root: LocalPath, stl: LocalPath, png: LocalPath) -> str:
    png.dirname.mkdir()
    local[OPENSCAD][
        "--backend=manifold", "-q", "--render", "--autocenter", "--viewall", f"--imgsize={PREVIEW_SIZE}",
        "-o", png, "-D", f"file={scad_value(str(stl))}", root / PREVIEW_SCAD,
    ].run_fg()
    return f"rendered {png.relative_to(root)}"


def write_stamp(part: Part) -> None:
    stamp = stamp_path(part)
    stamp.dirname.mkdir()
    stamp.write(json.dumps({"fingerprint": fingerprint(part)}), encoding="utf-8")


def build(part: Part, force: bool = False) -> list[str]:
    current = State.STALE if force else state(part)
    if current is State.UP_TO_DATE:
        return [current.value]
    if current is State.PREVIEW_MISSING:
        return [render_preview(part.root, part.stl, part.preview)]
    done = export_meshes(part)
    done.append(render_preview(part.root, part.stl, part.preview))
    write_stamp(part)
    return done
