# SCP Facility

A top-down facility builder set in the SCP Foundation universe, in the spirit of *Prison Architect*.
You lay floors, raise walls, install doors and zone rooms, then keep the site running and the anomalies contained.

![Boot sequence](docs/menu_boot.png)

![Main menu](docs/menu_main.png)

![Choosing a site location](docs/menu_new_game.png)

![Building in the Swiss Alps](docs/screenshot.png)

![Close-up of rooms](docs/closeup.png)

![Surface with a lift down to B1](docs/surface_lift.png)

![Sublevel 1: rooms dug out of bedrock](docs/underground.png)

![Zones map mode](docs/zones_view.png)

![Containment gate and keycard door](docs/doors.png)

![Keycard door close-up](docs/door_closeup.png)

## Running it

1. Install [Godot 4.6](https://godotengine.org/download) (standard build, no .NET needed).
2. Open Godot, choose **Import**, and select this folder's `project.godot`.
3. Press **F5** (Run Project). The main menu opens.
4. **New Facility**: pick a location on the world map, name your site, and press **Establish Facility**.

## Controls

| Input | Action |
|---|---|
| `1`–`6` | Inspect, Floor, Wall, Door, Zones, Erase |
| `Q` / `E` | Cycle material / room type |
| Left drag | Build (floors and zones fill a rectangle; walls draw an outline or a line) |
| Right click / `Esc` | Cancel drag, back to Inspect (`Esc` again opens the pause menu) |
| `WASD` / arrows, middle-mouse drag | Pan (hold `Shift` to pan faster) |
| Mouse wheel | Zoom toward the cursor |
| `Ctrl+Z` | Undo |
| `Tab` | Switch map mode: Build / Zones |
| `PgUp` / `PgDn` | Switch level: Surface / Sublevel 1 |
| `7` | Lift tool |
| `G` | Toggle grid |
| `F5` | Save (in game) |

## Current features (v0.2)

**Look and feel**
- Bleak terminal-style interface: bone-white text on near-black, warning red, hazard stripes
- Startup boot sequence (any key skips), fades between screens
- Film grain, scanlines, vignette and failing-light flicker over everything (toggle in Settings)
- Procedural sound, no audio files: facility hum, ventilation rumble, distant metallic thuds, terminal blips on buttons

**Menus**
- Main menu: New Facility, Load Save, Settings, Exit
- New Facility: world map with 7 site locations, each with its own budget, map size and terrain, plus a terrain survey preview you can reroll
- Load Save: one save slot per site name, with delete
- Settings (saved to `user://settings.cfg`): fullscreen, VSync, volume, camera pan speed, edge scrolling, grid
- Pause menu (`Esc`): resume, save, settings, exit to menu (warns about unsaved changes), quit

**Locations**

| Site | Difficulty | Budget | Terrain |
|---|---|---|---|
| Nevada Desert | Easy | $28,000 | Open desert, a few outcrops, 120×80 |
| Swiss Alps | Normal | $32,000 | Lots of granite to blast, small lakes |
| Scottish Highlands | Normal | $26,000 | Boulders and lochs |
| Pacific Atoll | Normal | $30,000 | Small island surrounded by ocean |
| Siberian Tundra | Hard | $18,000 | Huge map, ice ridges, frozen lakes |
| Amazon Basin | Hard | $22,000 | Dense jungle and a river |
| Antarctic Ice Shelf | Extreme | $15,000 | Pressure ridges, very low funding |

Obstacles block building until you clear them with **Erase → Clear** ($40 per tile). Water can't be built on.

**Levels**
- Every site has a **Surface** and an underground **Sublevel 1**, the same size and aligned
- The sublevel starts as solid bedrock. Building floors or walls digs it out automatically ($30 per tile), or use Erase → Excavate
- **Lifts** (tool `7`, $2,500) are 2×2 shafts placed on every level at once. They connect the levels; underground rooms are flagged until at least one lift exists
- Switch levels with `PgUp`/`PgDn` or the level buttons in the toolbar

**Build mode**

- 100×70 tile site with floors (concrete, clean tile, reinforced), walls (concrete, reinforced) and doors (standard, security, blast door)
- Doors must sit in a wall line, between two wall segments
- Door types: **Standard** (push button), **Keycard** (card reader), **Heavy Security** (card reader) and the 2-tile **Containment Gate**. Standard and keycard doors carry the facility emblem and motto; put your own logo at `assets/logo.png` to use it on doors and in the menu
- Map modes: the normal **Build** view shows the facility as it looks; the **Zones** view (`Tab`, or automatically while using the Zones tool) colours rooms by type with labels and outlines problem rooms
- Room zoning: Corridor, Containment Cell, D-Class Cell, Office, Research Lab, Security Post, Medical Bay, Storage
- Live room validation: size, flooring, enclosure, wall strength and door grade. Rooms that fail their requirements get a red outline, and the info panel explains why.
- Budget with build costs and 50% refunds on demolition
- Undo (100 steps), saves in `user://saves/`

## Room requirements

| Room | Min size | Floor | Walls | Door |
|---|---|---|---|---|
| Corridor | 1 | any built floor | not required | not required |
| Containment Cell | 9 | Reinforced | Reinforced | Containment Gate |
| D-Class Cell | 4 | any | Concrete+ | Heavy Security+ |
| Office | 9 | any | Concrete+ | Standard+ |
| Research Lab | 16 | Clean Tile | Concrete+ | Keycard+ |
| Security Post | 6 | any | Concrete+ | Keycard+ |
| Medical Bay | 12 | Clean Tile | Concrete+ | Standard+ |
| Storage | 4 | any | Concrete+ | Standard+ |

Room rules and costs live in `scripts/defs.gd`; locations in `scripts/locations.gd`.

## Project layout

```
scenes/boot.tscn          entry scene: terminal boot sequence
scenes/main_menu.tscn     main menu
scenes/new_game.tscn      world map / location select
scenes/game.tscn          the game itself
scripts/autoload/         GameState (scenes, save slots), Settings, ScreenFX (grain/fades), Audio (procedural sound)
shaders/screen_fx.gdshader, shaders/menu_bg.gdshader   overlay and menu backdrop
assets/fonts/             Share Tech Mono, Courier Prime, Oswald (SIL Open Font License)
scripts/ui/               menus, world map, emblem, settings panel, pause menu, shared theme
scripts/locations.gd      site locations and their terrain parameters
data/world_map.json       Natural Earth 1:110m land outlines (public domain)
tools/build_world_map.py  regenerates data/world_map.json
tools/gen_textures.py     regenerates the material textures in assets/textures/ (numpy + Pillow)
scripts/defs.gd           all static data: tiles, costs, colors, room rules
scripts/facility.gd       grid data model, room detection and validation, save format
scripts/game.gd           main controller: tools, build planning, money, undo, save/load
scripts/world_view.gd     renders the facility (feeds the shader, draws doors/labels)
shaders/facility.gdshader procedural terrain, water, floors, walls, shadows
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
- [x] Main menu, settings, save slots, world-map site selection with terrain
- [x] Underground sublevel with excavation, lifts between levels
- [ ] Staff and D-class agents with pathfinding through doors
- [ ] Needs and schedules (sleep, food, shifts)
- [ ] First SCP: containment requirements, breach conditions, breach events
- [ ] Furniture/objects (containment equipment, desks, beds)
- [ ] Funding from O5 Council based on research output and containment record
- [x] Procedural shader graphics: natural terrain, animated water, lit rocks/trees/ice, textured floors, walls with shadows
- [x] Terminal-style UI, boot sequence, screen effects, procedural ambience
- [ ] Furniture and character sprites

## Custom logo

The menu and the doors draw a built-in hexagon emblem. To use your own logo, put a PNG (with transparency) at `assets/logo.png`; the menu and all standard/keycard doors pick it up automatically.

## Custom door textures

Put your own door images in `assets/textures/custom/` (see the README there) to replace the built-in doors.

## Exporting

When you set up an export preset, add `data/*.json` under **Resources → Filters to export non-resource files**, or the world map will be missing in the exported build.

## License note

The SCP Foundation logo (`assets/logo.png`) comes from the SCP Wiki (scp-wiki.wikidot.com) and is licensed under
[CC BY-SA 3.0](https://creativecommons.org/licenses/by-sa/3.0/).

SCP Foundation content is licensed under [CC BY-SA 3.0](https://creativecommons.org/licenses/by-sa/3.0/).
Any SCP descriptions, names or concepts used in this game must credit their original authors and stay under CC BY-SA.
