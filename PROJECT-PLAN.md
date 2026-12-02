# Office cubicle openGrid wall – project plan

## What's done
- 12 × openGrid **Full** 9×9 tiles (252 × 252 × 6.8 mm), PETG, black + grey.
- OpenSCAD (2026 snapshot, `/Applications/OpenSCAD.app`, CLI `openscad`) + BOSL2 (`~/Documents/OpenSCAD/libraries/BOSL2`) installed.
- Cubicle hanger designed: [Cubicle Hanger/](<Cubicle Hanger/>).
- All accessories generated: [Generated/final/](<Generated/final/>).
- Rebuilds are coordinated by [Taskfile.yml](<Taskfile.yml>) (go-task, `/opt/homebrew/bin/task`). Run in this folder:
  - `task`: rebuilds whatever is out of date (STL + 3MF + preview PNG), in parallel. A full rebuild takes ~1 min 10 s.
  - `task --list`: shows the groups (`accessories`, `underware`, `hanger`, `connectors`) and the individual parts.
  - `task cable_hook`: rebuilds one part. `task cable_hook -- -f` forces it.
  - `task previews`: re-renders every preview PNG (~10 s).
  - `task check`: runs the build tool's tests (pytest) and type checks (mypy).
- Every part, its .scad and its parameters are listed in [parts.toml](<parts.toml>). Edit the parameters there.
- The work is done by `og`, a small Python tool in [tools/](<tools/>) (uv, plumbum, pydash). The Taskfile only calls it. The 3MF editing (mesh swap, path scrub) is the library [lib3mf-slicer-settings](https://github.com/gmarceau/lib3mf-slicer-settings), linked as an editable local checkout (`../../../lib3mf-slicer-settings` from `tools/`, i.e. a sibling of `3d-printing/`), so its edits apply here without a push. Its venv is `tools/.venv` (created by uv on first use).
  - A part rebuilds when its .scad (or an included library), its parameters, or one of its output files changes. Checksums are in `.task/og/`.
  - **3MFs saved from the slicer keep their settings.** If a .3mf has print settings (e.g. saved by Creality Print), the rebuild only replaces the mesh inside it. It keeps the settings, the plate placement and the thumbnails. The part stays centered where it was and on the bed. If the project holds several different objects, the rebuild stops with an error instead.
  - To do the same by hand with any STL: `task swap-mesh -- NEW.stl PROJECT.3mf`.
  - **Before committing a 3MF saved from the slicer, run `task scrub`.** Slicers write the full local path of each imported file into the 3MF. `task scrub` keeps only the file name. `task check` fails if a committed 3MF still has a local path.

## Layout: 6 wide × 2 tall = 1512 × 504 mm (54 × 18 cells of 28 mm)
The panel is ~3 tiles tall above the desk, so the board hangs from the top edge with ~1 tile of free wall below it.
The USB hub sits on the desk to the right of the monitor, so the cable-heavy items go on the **right**.

```
 col:  1        9 10      18 19      27 28      36 37      45 46      54
      +-[H]------+---------[H]--------+---------[H]--------+-------[H]-+
 TOP  |   T1     |   T2     |   T3     |   T4     |   T5     |   T6     |  rows 1-9
      | clay ledge 8×2      |           | photo   | headphone| lens     |
      | clay ledge 8×2      | OWL on    | ledge(s)| hook +   | cleaner  |
      | clay ledge 8×2      | shelf 4×3 | 8×2     | BoomPro  | holder   |
      +----------+----------+----------+----------+----------+----------+
 BOT  |   B1     |   B2     |   B3     |   B4     |   B5     |   B6     |  rows 10-18
      | Nano+MiFi| pen cups,| Anker    | charging ledges   | ARZOPA monitor  |
      | holder   | marker   | 112 W    |  Pixel  ¦h¦ (free)    ¦h¦ parking:  |
      | cols 1-5 | cup 3×3  | charger  | cols 28-33  35-40     | cols 42-54|
      |=============== Underware channel, row 18, cols 1-54, open at the right end ===============|
      +----------+----------+----------+----------+----------+----------+
 [H] = cubicle hanger. Each covers 2 cells × rows 1-2, e.g. cols 4-5, 18-19, 36-37, 50-51
 ¦h¦ = cable hook (cols 34 and 41)
```
- Tile colors: e.g. checkerboard, or grey top row with black bottom row. Accessories in the contrasting color.
- Leave rows 1-2 free where the hangers go.
- Vertical spacing: the owl needs ~4 free rows above its shelf (85 mm + glasses). Portrait 4×6 prints lean ~150 mm tall, so one ledge per tile. Landscape prints (~100 mm) allow two stacked ledges per tile.
- Charging cluster: no snug pockets. Two open 6×2 ledges sit side by side at about row 16. They have a 12 mm front lip and **no side walls**. Each device just stands on a ledge and leans back on the board.
  - Ledge 1: Pixel 7a in landscape, USB-C pointing right.
  - Ledge 2: free for now, kept for a later device. The MiFi and the Nano battery moved to one open-top holder at the left end of the bottom row (cols 1-5), so they lift straight out to take along. The pen cups and the marker cup shift right to make room (cols 6-18).
  - A small cable hook sits beside each ledge (cols 34 and 41). It parks the cable end when a device is unplugged.
  - The cables come from the 112 W charger (B3) along the Underware channel. They leave through its cord cutouts and go up to the hooks.
  - The charger's AC cord goes down behind the desk.
  - The ledges are one tile tall, so the 150 mm MiFi reaches about row 10.
- Inspiration: wall phone ledges with a side cable slot (Printables 1740566, and 1462707 "openGrid rounded shelf with cable cutout"), and wall phone holders with a charger hook.
- Hub → monitor/headphones: cables come up from the hub (desk, right) through the right end of the Underware channel. Branches go to the monitor cradle (B5/B6) and the headphone hook (T5). The keyboard stays on the desk.

## Cubicle hanger ([Cubicle Hanger/](<Cubicle Hanger/>))
An upside-down U that sits over the 3/4" (19 mm) panel top. Its front leg drops down **in front of** the board, and its 2×2 openConnect slots face the board.
- The slots are **reversed** (closed end at the bottom). The board's weight drives the snap heads into the closed ends, so gravity locks the hanger on rather than pulling it off.
- The board hangs flat against the panel. Its top edge sits 12 mm below the panel top, which leaves room for the 10.6 mm slide when you put the hanger on.
- Files:
  - [cubicle_hanger.scad](<Cubicle Hanger/cubicle_hanger.scad>): parametric. Set `panel_thickness` after you measure.
  - [cubicle_hanger_fit_test.3mf](<Cubicle Hanger/cubicle_hanger_fit_test.3mf>): an 8 mm slice of the U only (~10 min). **Print first.**
  - [cubicle_hanger_print.3mf](<Cubicle Hanger/cubicle_hanger_print.3mf>): the full hanger, already lying on its side for printing.
  - [openconnect_lib.scad](<Cubicle Hanger/openconnect_lib.scad>): mitufy's openConnect code (CC-BY).
- Print 4. PETG, 5 walls, 40 %+ infill, as oriented.
- Snaps: 4 per hanger = **16 × [openconnect_snap_symmetric_standard.3mf](<openconnect-opengrids-own-connector-system-model_files/Snaps for openGrid Standard STL/openconnect_snap_symmetric_standard.3mf>)**, pushed into the board **rotated 180° from normal (pointed end of the head facing DOWN)**.
- Assembly: lay the board face up. Push in the snaps. Put each hanger on so the heads enter the wide part of the slots, then slide the hanger toward the board's top edge until it clicks. Lift the board and lower it over the panel.

## Accessories ([Generated/](<Generated/>))
`task accessories` runs mitufy's generators (copied into [mitufy-generators/](<mitufy-generators/>), CC-BY-SA) with the measurements below. The parameters for each part are in [parts.toml](<parts.toml>).
- [raw/](<Generated/raw/>): the generator output.
- [final/](<Generated/final/>): what to print (currently identical to `raw/`; every rebuild copies over it).
- [previews/](<Generated/previews/>): renders, refreshed with every rebuild. For the other folders, the preview sits next to the STL (`X.stl` → `X.png`).

Every part mounts with openConnect: put a snap in the board where each slot will land (at least the top row), then slide the part down until it clicks. Use [openconnect_directional_standard_snap_folded.3mf](<openconnect-opengrids-own-connector-system-model_files/Snaps for openGrid Standard STL/openconnect_directional_standard_snap_folded.3mf>) (strongest), pointed end UP as normal.

| File (`Generated/final/`) | For | Key dims | Qty |
|---|---|---|---|
| [charging_ledge_6x2.3mf](<Generated/final/charging_ledge_6x2.3mf>) | Open charging ledge: 168 × 56 mm, 12 mm front lip, no side walls (cables come in from the sides) | Pixel 7a landscape / MiFi 150 × 74 + Nano 104 × 52 | **2** |
| [cable_hook.3mf](<Generated/final/cable_hook.3mf>) | Small J-hook beside each ledge, parks the USB-C cable end | 20 wide, 14 reach | **2** (+1 spare) |
| `usbc_clip_WxD.3mf`: [10x5](<Generated/final/usbc_clip_10x5.3mf>), [16x5](<Generated/final/usbc_clip_16x5.3mf>), [22x5](<Generated/final/usbc_clip_22x5.3mf>), [16x8](<Generated/final/usbc_clip_16x8.3mf>), [28x5](<Generated/final/usbc_clip_28x5.3mf>), [36x5](<Generated/final/usbc_clip_36x5.3mf>), [44x5](<Generated/final/usbc_clip_44x5.3mf>), [28x8](<Generated/final/usbc_clip_28x8.3mf>), [36x12](<Generated/final/usbc_clip_36x12.3mf>), [16x5_vertical](<Generated/final/usbc_clip_16x5_vertical.3mf>) | Test sizes of a cable clip (mitufy gadget clip, rectangular, closed ring). Cables run through the ring and their ends hang loose off the side. Push cables in where the ring's two ends meet at the front. 5 mm depth should stop a USB-C plug from pulling through. `_vertical` = the same ring turned 90° when screwed in. **Not a snap**: screws into an [expanding_snap.3mf](<Generated/final/expanding_snap.3mf>) | inner W × D mm | 1 of each to test |
| [expanding_snap.3mf](<Generated/final/expanding_snap.3mf>) | mitufy self-expanding threaded snap (Standard, directional) for the gadget clips | | 1 per clip |
| [pen_cup_2x4.3mf](<Generated/final/pen_cup_2x4.3mf>) | Art pens / pencils: 56 × 56 × 112 mm, tilted 15°. **Vase mode**, 0.6 mm line | | 3 |
| [marker_cup_3x3.3mf](<Generated/final/marker_cup_3x3.3mf>) | Markers / brushes: 84 × 56 × 84 mm, tilted 15°. **Vase mode** | | 1 |
| [battery_hotspot_holder.3mf](<Generated/final/battery_hotspot_holder.3mf>) | Open-top holder: Anker Nano battery (105 × 53 × 25, port on its left face, near the top) at the left, MiFi X PRO (150 × 74 × 18.9) at the right, both standing on end. Ports clear the 45 mm rim | 131 × 28 × 45 inside | 1 |
| [anker_charger_clamshell_Left.3mf](<Generated/final/anker_charger_clamshell_Left.3mf>) / [Right.3mf](<Generated/final/anker_charger_clamshell_Right.3mf>) | Anker 112 W 6-port charger (A2154) on the board. Its ports are on a 77 mm face, which is the top or bottom. Top + bottom cutouts for ports/cord | 76.8 × 81.6 × 32.9 → 78.5 wide × 83.5 tall × 34 inside | 1 pair |
| [ror_lens_cleaner_holder.3mf](<Generated/final/ror_lens_cleaner_holder.3mf>) | 2 × ROR 2 oz (Ø 36) + 1 bay for the rolled-up cloth | 3 round bays Ø 39 × 55 deep | 1 |
| [monitor_cradle_x2.3mf](<Generated/final/monitor_cradle_x2.3mf>) | ARZOPA Z1RC parking: J-cradles under the 2 bottom corners, ~13 mm gap, the monitor leans back on the board | 356 × 240 × 9 mm, 0.8 kg | **2** |
| [headphone_hook.3mf](<Generated/final/headphone_hook.3mf>) | Headphones: 40 mm wide saddle, 55 mm reach, trussed | | 1 |
| [boompro_hook.3mf](<Generated/final/boompro_hook.3mf>) | V-Moda BoomPro (coiled) | 20 mm wide | 1 |
| [owl_shelf_4x3.3mf](<Generated/final/owl_shelf_4x3.3mf>) | Owl eyeglasses holder (80 W × 72 D × 85 H mm). Trussed Standard shelf, 112 × 84 mm | | 1 |
| [clay_ledge_8x2.3mf](<Generated/final/clay_ledge_8x2.3mf>) | Kid's clay (2"×2") — slim ledge 224 × 56 mm, 4 mm front edge | | 3 |
| [photo_ledge_8x2.3mf](<Generated/final/photo_ledge_8x2.3mf>) | 4×6 prints, framed or loose — same ledge with a 10 mm lip so prints can lean back | | 2 |

## Cable channel ([Underware openGrid/](<Underware openGrid/>))
These are Underware for openGrid "monokini" clip-on channels. The SCADs come from [github.com/openGrid-3D/openGrid-openSCAD](https://github.com/openGrid-3D/openGrid-openSCAD) (`beta/monokini`, CC-BY-NC-SA). The L/T/S/X pieces are also there if needed later.
- [underware_I_6u_2cutouts.3mf](<Underware openGrid/underware_I_6u_2cutouts.3mf>): a straight channel, 168 mm (6 cells) × 26 × 22 mm. It has 2 cord cutouts through both walls. **Print 9** to cover cols 1-54 (the left end feeds the battery/hotspot holder).
- It clips straight onto the grid bars and is printed as generated. Rebuild with `task underware`.
- Where to get the official openGrid kit (instead of the Multiboard "Underware – Ultimate Cable Management" kit, which has a 25 mm pitch and doesn't fit):
  - [Underware for openGrid](https://www.printables.com/model/1214427-underware-for-opengrid-manage-your-cables-lite-ly) (Printables, David D): the main openGrid port. The channels snap straight onto the board. Downloaded to [Underware for openGrid - kit/](<Underware for openGrid - kit/>): `Channels/` (1x-8x), `Open Channels/`, `Channel variations/` (L/T/X/Y/S/Z, end caps), `Channel bridges/`, `Hooks/`, `Snaps/`, `Compatibility/`.
  - [Underware Starter Channel Pack for openGrid](https://makerworld.com/en/models/2354388-underware-starter-channel-pack-for-opengrid) (MakerWorld, Hands on Katie): the core channel pieces from Underware's original designer. Downloaded to [Underware_OpenGrid_StarterSet.3mf](<Underware for openGrid - kit/Starter Set (Hands on Katie)/Underware_OpenGrid_StarterSet.3mf>).
  - [Underware for openGrid Customizer](https://makerworld.com/en/models/1329404-underware-for-opengrid-customizer-beta) (MakerWorld): for lengths and cutouts that aren't in the packs.

## Tile connectors ([Connector/](<Connector/>))
- [connector_plate_70.3mf](<Connector/connector_plate_70.3mf>): 70 connectors on a 90 × 98 mm plate. **Print 2** (128 needed + spares).
- **Seam braces.** The bottom row hangs from the top row. openGrid says the edge connectors are mainly for alignment, and each one is held by only a ~0.15 mm lip at its pocket mouth. A seam brace is a plate of snaps across the seam: its top snaps go in the bottom cells of a top tile, its bottom snaps in the top cells of the tile below, so the snaps carry the bottom row. A Full board takes snaps from either face, so a brace can go on the back (hidden) or on the front (in free cells). (og-8pi)
  - Brace: Dark Dickens' "openGrid - Adhesive Wall Mount" ([MakerWorld 1376708](https://makerworld.com/en/models/1376708-opengrid-adhesive-wall-mount)), used without the tape. Files in [Dark Dickens double snap/](<Connector/Dark Dickens double snap/>):
    - [opengrid-adhesive-wall-mount-quad.3mf](<Connector/Dark Dickens double snap/opengrid-adhesive-wall-mount-quad.3mf>): **the one to use.** 2×2 snaps on a 53.6 mm square plate (8.4 mm overall: the 6.8 mm snaps + a 1.6 mm plate). Placed where 4 tiles meet, it braces the row seam and the column seam at once.
    - [opengrid-adhesive-wall-mount-double.3mf](<Connector/Dark Dickens double snap/opengrid-adhesive-wall-mount-double.3mf>): 1×2, kept as a spare option.
  - Where: one at each of the 5 points where 4 tiles meet on the row seam (cols 9/10, 18/19, 27/28, 36/37, 45/46), plus one in the middle of each bottom tile's top edge if the test shows it's needed.
- [connector-insert-tool.3mf](<Connector/connector-insert-tool.3mf>): print 1 as is.
- [connector_scale_test.3mf](<Connector/connector_scale_test.3mf>): the 100 % connectors were too large. This plate has one labelled row per size (99.5-97 %). Put the size that fits into `scale_pct` in [connector_plate.scad](<Connector/connector_plate.scad>), then run `task connectors`.
- Both plates use [opengrid-connector-single.stl](<Connector/opengrid-connector-single.stl>), which is one connector cut out of `opengrid-connector.3mf`. That file is a Creality plate of 51 connectors.

### ⚠️ Things already in this folder that won't work for this project
- **[spray-bottle-holder-for-opengrid-model_files/](<spray-bottle-holder-for-opengrid-model_files/>)** is for trigger spray bottles. Replaced by [ror_lens_cleaner_holder.3mf](<Generated/final/ror_lens_cleaner_holder.3mf>).
- [Mounts/](<Mounts/>) `opengrid-wall-mount*.3mf` are for screwing into a wall. They aren't needed now.
- Everything named `lite` is for openGrid Lite. Skip it.

## Print settings (PETG)
- Holders / clamshell: as generated (upright), 3 walls, 15–20 % infill.
- Pen/marker cups: **spiral vase mode**, 0.6 mm line width (0.4 nozzle OK), as generated.
- Underware channels: as generated, 2-3 walls.
- Connectors: 2-3 walls, at **half speed** — the scale test's first print came off the bed at full speed. The 50 % speeds, no brim, are in [parts.toml](<parts.toml>) (og applies them to the 3MF) and baked into [connector_plate_70.3mf](<Connector/connector_plate_70.3mf>); don't re-slice it at the default preset.
- Hooks, cradles, shelves: the generators lay them **on their side**. Keep that orientation. 4 walls, 25 % infill. The monitor cradles and owl shelf could use 5 walls.
- Hangers: 5 walls, 40 %+ infill.

## Build order (todo)
Links open the file (STL/3MF in the slicer via `open`).

### 1. Hanger fit test
- [x] 12 × openGrid Full 9×9 tiles (already printed)
- [x] Print 1 × [cubicle_hanger_fit_test.3mf](<Cubicle Hanger/cubicle_hanger_fit_test.3mf>)
- [x] Test on the cubicle panel top. If loose or tight, change `panel_thickness`/`panel_clearance` in [cubicle_hanger.scad](<Cubicle Hanger/cubicle_hanger.scad>), then run `task hanger` (rebuilds the fit test and the print).

### 2. Connectors
- [ ] Print 1 × [connector-insert-tool.3mf](<Connector/connector-insert-tool.3mf>)
- [x] First connectors (100 %): too large
- [x] Print 1 × [connector_scale_test.3mf](<Connector/connector_scale_test.3mf>): 4 connectors each at 99.5 / 99 / 98.5 / 98 / 97.5 / 97 %, one row per size with a labelled tab. Test one row at a time straight off the bed (the connectors aren't marked). → Result: **97 % fits.**
- [x] Set `scale_pct` in [connector_plate.scad](<Connector/connector_plate.scad>) to the size that fits, run `task connectors` (done, 97 %)
- [ ] Print 1 × [connector_plate_70.3mf](<Connector/connector_plate_70.3mf>) (70 connectors) and test-fit by joining 2 tiles
- [ ] Print the 2nd [connector_plate_70.3mf](<Connector/connector_plate_70.3mf>) (total 140; 128 needed)
- [x] Seam brace test: print 1 × [opengrid-adhesive-wall-mount-quad.3mf](<Connector/Dark Dickens double snap/opengrid-adhesive-wall-mount-quad.3mf>). On 2 tiles joined top-to-bottom, put it across the seam on the back, then hang ~5 kg from the bottom tile overnight (og-8pi).
- [ ] If it holds, print 4 more × [opengrid-adhesive-wall-mount-quad.3mf](<Connector/Dark Dickens double snap/opengrid-adhesive-wall-mount-quad.3mf>) (5 total, one per 4-tile corner), + up to 6 for the mid-edges if the test says so.

### 3. Hangers
- [ ] Print 16 × [openconnect_snap_symmetric_standard.3mf](<openconnect-opengrids-own-connector-system-model_files/Snaps for openGrid Standard STL/openconnect_snap_symmetric_standard.3mf>)
- [x] Print 2 × [cubicle_hanger_print.3mf](<Cubicle Hanger/cubicle_hanger_print.3mf>)
- [x] Test the hanger on 2 joined tiles on the panel. Insert its snaps **rotated 180°** (pointed end down).
- [ ] Print the other 2 × [cubicle_hanger_print.3mf](<Cubicle Hanger/cubicle_hanger_print.3mf>)

### 4. Board
- [ ] Assemble the 6×2 board flat (128 connectors)
- [ ] Put the 5 × [opengrid-adhesive-wall-mount-quad.3mf](<Connector/Dark Dickens double snap/opengrid-adhesive-wall-mount-quad.3mf>) seam braces on the back, one at each 4-tile corner on the row seam (cols 9/10, 18/19, 27/28, 36/37, 45/46), before hanging the board
- [ ] Put in the 16 hanger snaps, attach the 4 hangers, then hang the board

### 5. Accessory snaps
- [ ] Print [openconnect_directional_standard_snap_folded.3mf](<openconnect-opengrids-own-connector-system-model_files/Snaps for openGrid Standard STL/openconnect_directional_standard_snap_folded.3mf>): at least one per top-row slot of each accessory: **81** for the top rows, **125** to fill every slot (counted from the generators, at the quantities in this plan; the cable clips use their own expanding snaps). Print in batches as needed.

### 6. Charging + cables
- [ ] Print 1 × [battery_hotspot_holder.3mf](<Generated/final/battery_hotspot_holder.3mf>)
- [ ] Print [anker_charger_clamshell_Left.3mf](<Generated/final/anker_charger_clamshell_Left.3mf>) + [anker_charger_clamshell_Right.3mf](<Generated/final/anker_charger_clamshell_Right.3mf>) (1 pair)
- [ ] Print 2 × [charging_ledge_6x2.3mf](<Generated/final/charging_ledge_6x2.3mf>)
- [ ] Print 3 × [cable_hook.3mf](<Generated/final/cable_hook.3mf>) (2 + 1 spare)
- [ ] Cable clip test: print 1 of each `usbc_clip_*` + 1-2 × [expanding_snap.3mf](<Generated/final/expanding_snap.3mf>) (enough to try the clips one at a time). Keep the size that works, delete the others from [parts.toml](<parts.toml>) and the [Taskfile.yml](<Taskfile.yml>)
- [ ] Print 9 × [underware_I_6u_2cutouts.3mf](<Underware openGrid/underware_I_6u_2cutouts.3mf>)
- [ ] Mount everything, then run the cables (charger → channel → hooks; hub → channel right end → monitor)

### 7. Monitor, lens cleaner, headset
- [ ] Print 2 × [monitor_cradle_x2.3mf](<Generated/final/monitor_cradle_x2.3mf>)
- [ ] Print 1 × [ror_lens_cleaner_holder.3mf](<Generated/final/ror_lens_cleaner_holder.3mf>)
- [ ] Print 1 × [headphone_hook.3mf](<Generated/final/headphone_hook.3mf>)
- [ ] Print 1 × [boompro_hook.3mf](<Generated/final/boompro_hook.3mf>)

### 8. Display + art supplies
- [ ] Print 1 × [owl_shelf_4x3.3mf](<Generated/final/owl_shelf_4x3.3mf>)
- [ ] Print 1 × [Owl eyeglasses holder - assembly.3mf](<external/Owl eyeglasses holder - assembly.3mf>) (if not already printed; `external/` holds local symlinks to files kept outside this repo, not committed)
- [ ] Print 3 × [clay_ledge_8x2.3mf](<Generated/final/clay_ledge_8x2.3mf>)
- [ ] Print 2 × [photo_ledge_8x2.3mf](<Generated/final/photo_ledge_8x2.3mf>)
- [ ] Print 3 × [pen_cup_2x4.3mf](<Generated/final/pen_cup_2x4.3mf>) (vase mode)
- [ ] Print 1 × [marker_cup_3x3.3mf](<Generated/final/marker_cup_3x3.3mf>) (vase mode)

## Open questions / check after the first prints
- [x] MiFi: its USB-C is on a long side, so it stands on its short end with the display sideways. That's fine (the display doesn't matter).
- [ ] The cable hook's 14 mm reach is sized for 1-2 USB-C cables. If it's too small, increase `hook_length` under `[parts.cable_hook]` in [parts.toml](<parts.toml>) and run `task`.
- [ ] Cable clips: which size works, which orientation (Horizontal or `_vertical`), and do they replace the cable hooks?
- [x] Anker charger: the ports are on the 77 mm face. The clamshell is now sized to it (77 wide, ports up or down).
- [ ] Seam braces: does the 2×2 hold on the back, and are the 5 corner braces enough, or add the mid-edge ones? (og-8pi)
