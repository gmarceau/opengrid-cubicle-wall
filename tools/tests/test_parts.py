from __future__ import annotations

import re
from typing import Any

import pytest
import yaml
from plumbum.path.local import LocalPath

from ogbuild.parts import PartsError, find_root, groups_of, load_parts, read_text, scad_value

from .conftest import REAL_ROOT


@pytest.mark.parametrize(
    ("value", "literal"),
    [
        (True, "true"),
        (False, "false"),
        (6, "6"),
        (82.5, "82.5"),
        ("Slim", '"Slim"'),
        ("Top Corners", '"Top Corners"'),
        ('say "hi"', '"say \\"hi\\""'),
        ("café", '"café"'),
    ],
)
def test_scad_value(value: str | bool | int | float, literal: str) -> None:
    assert scad_value(value) == literal


def test_find_root_walks_up(mini: LocalPath) -> None:
    assert find_root(mini / "src" / "lib") == mini


def test_find_root_fails_without_parts_toml(tmp: LocalPath) -> None:
    with pytest.raises(PartsError):
        find_root(tmp)


def test_mini_parts_paths_and_defines(mini: LocalPath) -> None:
    parts = load_parts(mini)
    cube = parts["cube"]
    assert cube.scad == mini / "src" / "box.scad"
    assert cube.stl == mini / "out" / "cube.stl"
    assert cube.copy_threemf == mini / "final" / "cube.3mf"
    assert cube.preview == mini / "previews" / "cube.png"
    assert cube.lib_files() == [mini / "src" / "lib" / "common.scad"]
    assert cube.defines() == ["-D", "size=4", "-D", 'label="a \\"quoted\\" name"', "-D", "solid=true"]


def test_extends_merges_params(mini: LocalPath) -> None:
    parts = load_parts(mini)
    big = parts["cube_big"]
    assert big.params == {"size": 9, "label": 'a "quoted" name', "solid": True}
    assert big.desc == "a bigger box"
    assert big.scad == parts["cube"].scad
    assert big.out == mini / "out" / "cube_big"


# ---------------------------------------------------------------- print tables


def test_print_tables_merge_group_extends_and_part(tmp: LocalPath) -> None:
    (tmp / "parts.toml").write(
        """\
        [groups.things]
        out = "out/{name}"
        print = { wall_loops = 2, layer_height = 0.28 }

        [parts.a]
        group = "things"
        scad = "x.scad"
        print = { wall_loops = 3, sparse_infill_density = "40%" }

        [parts.b]
        group = "things"
        scad = "x.scad"

        [parts.c]
        extends = "a"
        group = "things"
        scad = "x.scad"
        """,
        encoding="utf-8",
    )
    parts = load_parts(tmp)
    assert parts["a"].print == {"wall_loops": 3, "layer_height": 0.28, "sparse_infill_density": "40%"}
    assert parts["c"].print == parts["a"].print  # inherited through extends
    assert parts["b"].print == {"wall_loops": 2, "layer_height": 0.28}  # the group's defaults


def test_print_settings_bad_value_is_an_error(tmp: LocalPath) -> None:
    (tmp / "parts.toml").write(
        """\
        [groups.things]
        out = "out/{name}"

        [parts.a]
        group = "things"
        scad = "x.scad"
        print = { when = 2026-01-01 }
        """,
        encoding="utf-8",
    )
    with pytest.raises(PartsError, match="bad print setting 'when'"):
        load_parts(tmp)


def test_mini_parts_print_table(mini: LocalPath) -> None:
    parts = load_parts(mini)
    assert parts["cube"].print == {}
    assert parts["cube_settings"].print == {
        "wall_loops": 3,
        "sparse_infill_density": "40%",
        "fan_max_speed": [25],
    }
    assert parts["cube_big"].print == {}


def test_extends_cycle_is_an_error(mini: LocalPath) -> None:
    (mini / "parts.toml").write(
        '[groups.g]\nout = "{name}"\n[parts.a]\nextends = "b"\n[parts.b]\nextends = "a"\n', encoding="utf-8"
    )
    with pytest.raises(PartsError, match="cycle"):
        load_parts(mini)


def test_unknown_group_is_an_error(mini: LocalPath) -> None:
    (mini / "parts.toml").write('[parts.a]\ngroup = "nope"\nscad = "x.scad"\n', encoding="utf-8")
    with pytest.raises(PartsError, match="unknown group"):
        load_parts(mini)


def test_preview_defaults_next_to_output(mini: LocalPath) -> None:
    (mini / "parts.toml").write('[groups.g]\nout = "o/{name}"\n[parts.a]\ngroup = "g"\nscad = "x.scad"\n', encoding="utf-8")
    assert load_parts(mini)["a"].preview == mini / "o" / "a.png"


# ---------------------------------------------------------------- the real project


def test_real_parts_sources_exist() -> None:
    parts = load_parts(REAL_ROOT)
    assert len(parts) == 30
    for part in parts.values():
        assert part.scad.exists(), part.name
        for pattern in part.libs:
            assert REAL_ROOT // pattern, f"{part.name}: {pattern} matches nothing"


def test_clamshell_halves_differ_only_by_side() -> None:
    parts = load_parts(REAL_ROOT)
    left, right = parts["anker_charger_clamshell_Left"], parts["anker_charger_clamshell_Right"]
    assert left.params | {"generate_holder_part": "Right"} == right.params
    assert left.scad == right.scad


def test_hanger_has_the_print_settings_of_og_k4k() -> None:
    assert load_parts(REAL_ROOT)["cubicle_hanger_print"].print == {
        "wall_loops": 5,
        "sparse_infill_density": "40%",
        "layer_height": 0.2,
        "outer_wall_speed": 100,
        "inner_wall_speed": 100,
        "fan_max_speed": 50,
    }


def _taskfile() -> dict[str, Any]:
    data: dict[str, Any] = yaml.safe_load(read_text(REAL_ROOT / "Taskfile.yml"))
    return data


def test_taskfile_has_one_task_per_part() -> None:
    tasks = _taskfile()["tasks"]
    for name in load_parts(REAL_ROOT):
        assert name in tasks, f"Taskfile.yml has no task for part {name}"
        assert tasks[name]["cmds"] == [{"task": "build", "vars": {"PART": "{{.TASK}}"}}]


def test_taskfile_groups_match_parts_toml() -> None:
    tasks = _taskfile()["tasks"]
    for group, names in groups_of(load_parts(REAL_ROOT)).items():
        assert sorted(tasks[group]["deps"]) == sorted(names), group
    assert sorted(tasks["default"]["deps"]) == sorted(groups_of(load_parts(REAL_ROOT)))


SHELL_CODE = re.compile(r"[|;&<>`$]|\b(if|then|for|do|mkdir|cp|mv|rm|echo|test)\b")


def test_taskfile_cmds_are_single_commands_without_shell_code() -> None:
    for name, task in _taskfile()["tasks"].items():
        for cmd in task.get("cmds", []):
            text = cmd if isinstance(cmd, str) else cmd.get("cmd", "")
            # {{.VAR}} templates are fine; anything shell-like belongs in the og tool.
            assert not SHELL_CODE.search(re.sub(r"\{\{[^}]*\}\}", "", text)), f"{name}: {text!r}"
