"""Loads parts.toml: the list of generated parts, their OpenSCAD sources, parameters and print
settings."""

from __future__ import annotations

import json
import tomllib
from dataclasses import dataclass
from typing import Any, TypeGuard

import pydash as py_
from plumbum import local
from plumbum.path.local import LocalPath

PARTS_FILE = "parts.toml"

Param = str | bool | int | float
PrintValue = Param | list[Param]
"""One slicer print setting as written in parts.toml: a string, number or boolean, or a list of
those (one per extruder/filament)."""


def is_print_value(value: object) -> TypeGuard[PrintValue]:
    """TOML values a print setting may take (a nested table or date would be a typo)."""
    if isinstance(value, (str, bool, int, float)):
        return True
    return isinstance(value, list) and all(isinstance(item, (str, bool, int, float)) for item in value)


class PartsError(Exception):
    pass


def read_text(path: LocalPath) -> str:
    data = path.read(encoding="utf-8")
    return data if isinstance(data, str) else data.decode("utf-8")


def read_bytes(path: LocalPath) -> bytes:
    data = path.read(mode="rb")
    return data if isinstance(data, bytes) else data.encode("utf-8")


def find_root(start: LocalPath | None = None) -> LocalPath:
    """The project folder: the first folder at or above `start` that has a parts.toml."""
    here = start if start is not None else local.path(local.cwd)
    for folder in [here, *here.parents]:
        if (folder / PARTS_FILE).exists():
            return folder
    raise PartsError(f"no {PARTS_FILE} found at or above {here}")


def scad_value(value: Param) -> str:
    """Formats a parameter as an OpenSCAD literal (for -D name=value)."""
    if isinstance(value, bool):  # before int: bool is an int subclass
        return "true" if value else "false"
    if isinstance(value, str):
        return json.dumps(value, ensure_ascii=False)
    if isinstance(value, (int, float)):
        return repr(value)
    raise PartsError(f"unsupported parameter value {value!r}")


@dataclass(frozen=True)
class Part:
    name: str
    group: str
    desc: str
    root: LocalPath
    scad: LocalPath
    libs: tuple[str, ...]  # globs, relative to root
    out: LocalPath  # without extension
    copy: LocalPath | None  # without extension
    preview: LocalPath
    params: dict[str, Param]
    print: dict[str, PrintValue]
    """Slicer (Creality/Orca) print settings, keys verbatim from project_settings.config, applied
    to the part's slicer-project 3MFs."""

    @property
    def stl(self) -> LocalPath:
        return with_ext(self.out, ".stl")

    @property
    def threemf(self) -> LocalPath:
        return with_ext(self.out, ".3mf")

    @property
    def copy_stl(self) -> LocalPath | None:
        return None if self.copy is None else with_ext(self.copy, ".stl")

    @property
    def copy_threemf(self) -> LocalPath | None:
        return None if self.copy is None else with_ext(self.copy, ".3mf")

    def defines(self) -> list[str]:
        """OpenSCAD command-line overrides: ["-D", "name=value", ...]."""
        return py_.flatten([["-D", f"{k}={scad_value(v)}"] for k, v in self.params.items()])

    def lib_files(self) -> list[LocalPath]:
        files: set[LocalPath] = set()
        for pattern in self.libs:
            files.update(self.root // pattern)
        return sorted(files, key=str)

    def threemf_outputs(self) -> list[LocalPath]:
        return [p for p in [self.threemf, self.copy_threemf] if p is not None]

    def rel(self, path: LocalPath) -> str:
        return str(path.relative_to(self.root))


def with_ext(path: LocalPath, ext: str) -> LocalPath:
    # Not with_suffix(): part names may contain dots.
    return local.path(str(path) + ext)


def _resolve_raw(name: str, raw_parts: dict[str, Any], seen: tuple[str, ...] = ()) -> dict[str, Any]:
    if name in seen:
        raise PartsError(f"`extends` cycle: {' -> '.join([*seen, name])}")
    if name not in raw_parts:
        raise PartsError(f"unknown part {name!r}" + (f" (extended by {seen[-1]!r})" if seen else ""))
    raw: dict[str, Any] = raw_parts[name]
    base_name = raw.get("extends")
    if base_name is None:
        return dict(raw)
    base = _resolve_raw(base_name, raw_parts, (*seen, name))
    merged: dict[str, Any] = py_.merge({}, base, py_.omit(raw, "extends"))
    return merged


def _template(text: str, name: str) -> str:
    return text.replace("{name}", name)


def _print_settings(name: str, group: dict[str, Any], raw: dict[str, Any]) -> dict[str, PrintValue]:
    """Merges the group's and the part's `print` tables (the part wins) and checks the values: each
    must be a string, number, boolean or list of those (the slicer's name -> value)."""
    merged: dict[str, Any] = py_.merge({}, group.get("print", {}), raw.get("print", {}))
    for key, value in merged.items():
        if not is_print_value(value):
            raise PartsError(
                f"part {name!r}: bad print setting {key!r}: expected a string, number, boolean or"
                f" list of those, got {value!r}"
            )
    return merged


def load_parts(root: LocalPath) -> dict[str, Part]:
    data = tomllib.loads(read_text(root / PARTS_FILE))
    groups: dict[str, Any] = data.get("groups", {})
    raw_parts: dict[str, Any] = data.get("parts", {})
    parts: dict[str, Part] = {}
    for name in raw_parts:
        raw = _resolve_raw(name, raw_parts)
        group_name = raw.get("group")
        if group_name not in groups:
            raise PartsError(f"part {name!r}: unknown group {group_name!r}")
        group: dict[str, Any] = groups[group_name]
        for key in ("scad",):
            if key not in raw:
                raise PartsError(f"part {name!r}: missing {key!r}")
        out = root / _template(group["out"], name)
        copy = group.get("copy")
        preview = group.get("preview")
        parts[name] = Part(
            name=name,
            group=group_name,
            desc=raw.get("desc", ""),
            root=root,
            scad=root / group.get("scad_dir", ".") / raw["scad"],
            libs=tuple(group.get("libs", [])),
            out=out,
            copy=None if copy is None else root / _template(copy, name),
            preview=with_ext(out, ".png") if preview is None else root / _template(preview, name),
            params=dict(raw.get("params", {})),
            print=_print_settings(name, group, raw),
        )
    return parts


def groups_of(parts: dict[str, Part]) -> dict[str, list[str]]:
    grouped: dict[str, list[Part]] = py_.group_by(list(parts.values()), "group")
    return {g: [p.name for p in ps] for g, ps in grouped.items()}
