# SCP Facility

A top-down facility builder set in the SCP Foundation universe, in the spirit of *Prison Architect*.
You lay floors, raise walls, install doors and zone rooms, then keep the site running and the anomalies contained.

![Screenshot](docs/screenshot.png)

## Running it

1. Install [Godot 4.6](https://godotengine.org/download) (standard build, no .NET needed).
2. Open Godot, choose **Import**, and select this folder's `project.godot`.
3. Press **F5** (Run Project).

## Controls

| Input | Action |
|---|---|
| `1`–`6` | Inspect, Floor, Wall, Door, Zones, Erase |
| `Q` / `E` | Cycle material / room type |
| Left drag | Build (floors and zones fill a rectangle; walls draw an outline or a line) |
| Right click / `Esc` | Cancel drag, back to Inspect |
| `WASD` / arrows, middle-mouse drag | Pan (hold `Shift` to pan faster) |
| Mouse wheel | Zoom toward the cursor |
| `Ctrl+Z` | Undo |
| `G` | Toggle grid |
| `F5` / `F9` | Save / load (in game) |

## Current features (v0.1: build mode)

- 100×70 tile site with floors (concrete, clean tile, reinforced), walls (concrete, reinforced) and doors (standard, security, blast door)
- Doors must sit in a wall line, between two wall segments
- Room zoning: Corridor, Containment Cell, D-Class Cell, Office, Research Lab, Security Post, Medical Bay, Storage
- Live room validation: size, flooring, enclosure, wall strength and door grade. Rooms that fail their requirements get a red outline, and the info panel explains why.
- Budget with build costs and 50% refunds on demolition
- Undo (100 steps), save/load to `user://facility_save.json`

## Room requirements

| Room | Min size | Floor | Walls | Door |
|---|---|---|---|---|
| Corridor | 1 | any built floor | not required | not required |
| Containment Cell | 9 | Reinforced | Reinforced | Blast Door |
| D-Class Cell | 4 | any | Concrete+ | Security+ |
| Office | 9 | any | Concrete+ | Standard+ |
| Research Lab | 16 | Clean Tile | Concrete+ | Security+ |
| Security Post | 6 | any | Concrete+ | Security+ |
| Medical Bay | 12 | Clean Tile | Concrete+ | Standard+ |
| Storage | 4 | any | Concrete+ | Standard+ |

All values live in `scripts/defs.gd`. Change them there.

## Project layout

```
scenes/main.tscn          entry scene (just the Game node)
scripts/defs.gd           all static data: tiles, costs, colors, room rules
scripts/facility.gd       grid data model, room detection and validation, save format
scripts/game.gd           main controller: tools, build planning, money, undo, save/load
scripts/world_view.gd     draws the facility
scripts/overlay.gd        draws build previews and the hover cursor
scripts/facility_camera.gd  pan/zoom camera
scripts/hud.gd            UI, built in code
tests/smoke_test.gd       headless gameplay test
tests/screenshot.gd       renders a demo facility to a PNG
```

## Tests

```sh
godot --headless --path . --import
godot --headless --path . --script res://tests/smoke_test.gd
```

## Roadmap

- [x] Build mode: floors, walls, doors, zones, room validation, budget, undo, save/load
- [ ] Staff and D-class agents with pathfinding through doors
- [ ] Needs and schedules (sleep, food, shifts)
- [ ] First SCP: containment requirements, breach conditions, breach events
- [ ] Furniture/objects (containment equipment, desks, beds)
- [ ] Funding from O5 Council based on research output and containment record
- [ ] Sprite art to replace the placeholder shapes

## License note

SCP Foundation content is licensed under [CC BY-SA 3.0](https://creativecommons.org/licenses/by-sa/3.0/).
Any SCP descriptions, names or concepts used in this game must credit their original authors and stay under CC BY-SA.
