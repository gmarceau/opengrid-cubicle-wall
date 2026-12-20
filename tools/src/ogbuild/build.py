"""Builds one part: OpenSCAD -> STL + 3MF (+ copies) + preview PNG, only when out of date."""

from __future__ import annotations

import hashlib
import json
from enum import Enum

from lib3mf_slicer_settings import (
    Copied,
    Stored,
    apply_print_settings,
    is_slicer_project,
    put_3mf,
)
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
    """Hash of everything a part's mesh and print settings depend on: its .scad, libraries,
    parameters, print settings, outputs."""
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
    add(json.dumps(part.print, sort_keys=True))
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
    done = [f"wrote {part.rel(part.stl)}", *install_3mf(part, new_3mf, part.threemf)]
    if part.copy is not None and part.copy_stl is not None and part.copy_threemf is not None:
        part.copy.dirname.mkdir()
        part.stl.copy(part.copy_stl, override=True)
        done += [
            f"wrote {part.rel(part.copy_stl)}",
            *install_3mf(part, new_3mf, part.copy_threemf),
        ]
    new_3mf.delete()
    return done


def install_3mf(part: Part, new_3mf: LocalPath, dst: LocalPath) -> list[str]:
    """Puts the freshly generated 3MF at dst, worded for the done list: a fresh copy is simply
    written; a slicer project keeps its settings (its mesh swapped in place) and gets the part's
    print settings applied."""
    put = put_3mf(new_3mf, dst)
    rel = part.rel(dst)
    if isinstance(put, Copied):
        done = [f"wrote {rel}"]
        if part.print:
            done.append(_plain_3mf_warning(part, dst))
        return done
    note = " (per-triangle painting was dropped)" if put.report.dropped_paint else ""
    done = [f"updated the mesh inside slicer project {rel}, settings kept{note}"]
    if part.print:
        done.append(print_settings_done(part, dst))
    return done


def stored_text(value: Stored) -> str:
    """One stored slicer setting for humans: '0.2'; a per-extruder list as '200 / 200'."""
    return value if isinstance(value, str) else " / ".join(value)


def print_settings_done(part: Part, dst: LocalPath) -> str:
    """Applies the part's print table (from parts.toml) to ONE of its 3MF outputs, worded for the
    done list of build or print-settings."""
    rel = part.rel(dst)
    if not dst.exists():
        return f"{rel}: no 3MF yet, run `og build {part.name}` first"
    if not is_slicer_project(dst):
        return _plain_3mf_warning(part, dst)
    report = apply_print_settings(dst, part.print)
    if not report.changes:
        return f"print settings of {rel}: already applied"
    changed = ", ".join(
        f"{key} {stored_text(old)} -> {stored_text(new)}" for key, (old, new) in report.changed.items()
    )
    unclassified = report.unclassified
    extra = "" if not unclassified else (
        f"; unclassified keys were set but not marked changed from the preset: {', '.join(unclassified)}"
    )
    return f"applied print settings to {rel}: {changed}{extra}"


def _plain_3mf_warning(part: Part, dst: LocalPath) -> str:
    rel = part.rel(dst)
    return (
        f"warning: {rel}: is a plain 3MF, not a slicer project, so the print settings were not"
        f" applied; open it in the slicer and save it once, then run `og print-settings"
        f" {part.name}`"
    )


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
