# openGrid cubicle wall

A 6 × 2 tile [openGrid](https://www.printables.com/model/1214361-opengrid-walldesk-mounting-framework-and-ecosystem)
board that hangs over the top edge of an office cubicle panel, plus the accessories that go on it
(charging ledges, cable hooks, pen cups, monitor cradles, headphone hook, shelves, Underware cable channel).

- **[PROJECT-PLAN.md](PROJECT-PLAN.md)**: layout, parts, print settings and build order.
- **[parts.toml](parts.toml)**: every generated part with its OpenSCAD parameters.
- **[Taskfile.yml](Taskfile.yml)** + **[tools/](tools/)**: the build. Generated STL/3MF/PNG files are not
  committed; rebuild them.

## Build

Needs [OpenSCAD](https://openscad.org) 2026+ with [BOSL2](https://github.com/BelfrySCAD/BOSL2),
[go-task](https://taskfile.dev) and [uv](https://docs.astral.sh/uv/).

```sh
task              # rebuild whatever is out of date (STL + 3MF + preview PNG)
task --list       # groups and individual parts
task check        # tests + type checks of the build tool
```

3MF files saved from a slicer (with print settings) are never overwritten: the build only swaps the
mesh inside them.

## Third-party files and licenses

This repository includes files by other designers, under their own licenses:

| Files | Source | Author | License |
|---|---|---|---|
| `mitufy-generators/`, `Cubicle Hanger/openconnect_lib.scad` (extract) | [mitufy/opengrid-projects](https://github.com/mitufy/opengrid-projects) | mitufy | [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) |
| `openconnect-opengrids-own-connector-system-model_files/` | [openConnect – openGrid's own connector system](https://www.printables.com/model/1559478) | mitufy | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) |
| `Underware openGrid/monokini_*.scad` | [openGrid-3D/openGrid-openSCAD](https://github.com/openGrid-3D/openGrid-openSCAD) (`beta/monokini`) | Hands on Katie, BlackjackDuck, Pedro Leite | [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/) |
| `Underware for openGrid - kit/` (except the starter set) | [Underware for openGrid](https://www.printables.com/model/1214427-underware-for-opengrid-manage-your-cables-lite-ly) | David D | [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/) |
| `Underware for openGrid - kit/Starter Set (Hands on Katie)/` | [Underware Starter Channel Pack for openGrid](https://makerworld.com/en/models/2354388-underware-starter-channel-pack-for-opengrid) | Hands on Katie | [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/) |
| `Connector/opengrid-connector.3mf`, `opengrid-lite-connector.3mf`, `connector-insert-tool.3mf` | [openGrid](https://www.printables.com/model/1214361-opengrid-walldesk-mounting-framework-and-ecosystem) | David D | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) |

Parts generated from these files carry the license of their source (non-commercial use for the
Underware channel).
