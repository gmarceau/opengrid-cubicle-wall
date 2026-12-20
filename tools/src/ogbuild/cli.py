"""`og`: command line of the build tool. Run from the project folder (or below it)."""

from __future__ import annotations

import sys

from lib3mf_slicer_settings import ThreeMFError, private_paths, read_mesh, read_print_settings, scrub_paths, swap_mesh
from plumbum import cli, local
from plumbum.commands.processes import ProcessExecutionError

from .build import build, print_settings_done, render_preview, stored_text
from .parts import PartsError, find_root, load_parts

SKIPPED_DIRS = {".git", ".task", ".venv", "external", "node_modules"}


def _say(name: str, messages: list[str]) -> None:
    for message in messages:
        print(f"{name}: {message}", flush=True)


class Og(cli.Application):
    """Builds the openGrid wall parts listed in parts.toml (OpenSCAD -> STL, 3MF, preview PNG)."""

    PROGNAME = "og"

    def main(self, *args: str) -> int:
        if args:
            print(f"unknown command {args[0]!r}", file=sys.stderr)
            return 1
        if not self.nested_command:
            self.help()
            return 1
        return 0


@Og.subcommand("build")
class Build(cli.Application):
    """Rebuilds the given parts (all if none) when they are out of date."""

    force = cli.Flag(["-f", "--force"], help="Rebuild even if up to date")

    def main(self, *names: str) -> int:
        try:
            parts = load_parts(find_root())
            for name in names:
                if name not in parts:
                    raise PartsError(f"unknown part {name!r} (see `og list`)")
            for name in names or list(parts):
                _say(name, build(parts[name], force=self.force))
        except (PartsError, ThreeMFError, ProcessExecutionError) as error:
            print(f"error: {error}", file=sys.stderr)
            return 1
        return 0


@Og.subcommand("previews")
class Previews(cli.Application):
    """Re-renders the preview PNG of every part (or the given ones) from its current STL."""

    def main(self, *names: str) -> int:
        try:
            root = find_root()
            parts = load_parts(root)
            for name in names or list(parts):
                part = parts[name]
                if part.stl.exists():
                    _say(name, [render_preview(root, part.stl, part.preview)])
                else:
                    _say(name, ["no STL yet, skipped"])
        except (PartsError, ProcessExecutionError, KeyError) as error:
            print(f"error: {error}", file=sys.stderr)
            return 1
        return 0


@Og.subcommand("swap-mesh")
class SwapMesh(cli.Application):
    """Puts the mesh of NEW (.stl or plain .3mf) into slicer project PROJECT, keeping its settings."""

    def main(self, new: str, project: str) -> int:
        try:
            report = swap_mesh(local.path(project), read_mesh(local.path(new)))
        except ThreeMFError as error:
            print(f"error: {error}", file=sys.stderr)
            return 1
        size = " x ".join(f"{v:.2f}" for v in report.new_size)
        print(f"{project}: replaced the mesh of {report.copies} copy(ies), now {size} mm; settings kept")
        if report.dropped_paint:
            print("warning: per-triangle painting (supports/seams/colors) was dropped", file=sys.stderr)
        return 0


@Og.subcommand("print-settings")
class PrintSettings(cli.Application):
    """Applies the `print` tables of parts.toml to the parts' 3MFs, without rebuilding."""

    def main(self, *names: str) -> int:
        try:
            parts = load_parts(find_root())
            for name in names:
                if name not in parts:
                    raise PartsError(f"unknown part {name!r} (see `og list`)")
            for name in names or list(parts):
                part = parts[name]
                if not part.print:
                    _say(name, ["no print table in parts.toml"])
                    continue
                _say(name, [print_settings_done(part, path) for path in part.threemf_outputs()])
        except (PartsError, ThreeMFError, OSError, ValueError) as error:  # zipfile.BadZipFile: ValueError
            print(f"error: {error}", file=sys.stderr)
            return 1
        return 0


@Og.subcommand("show-settings")
class ShowSettings(cli.Application):
    """Reads print settings back from slicer project PROJECT.3mf (KEYs to show; all when none)."""

    def main(self, project: str, *keys: str) -> int:
        try:
            settings = read_print_settings(local.path(project))
        except (ThreeMFError, OSError, ValueError) as error:  # zipfile.BadZipFile: ValueError
            print(f"error: {error}", file=sys.stderr)
            return 1
        for key in keys:
            if key not in settings:
                print(f"error: {project}: no setting {key!r} in the project", file=sys.stderr)
                return 1
        for key in keys or sorted(settings):
            print(f"{key} = {stored_text(settings[key])}")
        return 0


@Og.subcommand("scrub")
class Scrub(cli.Application):
    """Cuts the absolute source paths that slicers store in 3MFs down to file names.
    Checks the given 3MFs, or every 3MF of the project if none are given."""

    def main(self, *files: str) -> int:
        root = find_root()
        paths = [local.path(f) for f in files] or sorted(
            p for p in root.walk(dir_filter=lambda d: d.name not in SKIPPED_DIRS) if p.suffix.lower() == ".3mf"
        )
        left = 0
        for path in paths:
            try:
                changed = scrub_paths(path)
                remaining = private_paths(path)
            except (ThreeMFError, OSError, ValueError) as error:  # zipfile.BadZipFile is a ValueError
                print(f"error: {path}: {error}", file=sys.stderr)
                return 1
            shown = path.relative_to(root) if str(path).startswith(str(root) + "/") else path
            if changed:
                print(f"{shown}: replaced {changed} source path(s) by file names")
            for found in remaining:
                print(f"warning: {shown}: still has a local path in {found.entry}: {found.path}", file=sys.stderr)
            left += len(remaining)
        return 1 if left else 0


@Og.subcommand("list")
class List(cli.Application):
    """Lists the parts: name, group, description."""

    def main(self) -> int:
        parts = load_parts(find_root())
        width = max(len(n) for n in parts)
        for part in parts.values():
            print(f"{part.name:<{width}}  {part.group:<12} {part.desc}")
        return 0


def main() -> None:
    Og.run()
