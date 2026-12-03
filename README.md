# SCP Facility

A top-down facility builder set in the SCP Foundation universe, in the spirit of *Prison Architect*.
You lay floors, raise walls, install doors and zone rooms, then keep the site running and the anomalies contained.

![Boot sequence](docs/menu_boot.png)

![Main menu](docs/menu_main.png)

![Choosing a site location](docs/menu_new_game.png)

![Main menu](docs/menu_main.png)

![Loading screen](docs/menu_loading.png)

![Building in the Swiss Alps](docs/screenshot.png)

![The Example Site (main menu > Example Site): the walled Entrance Zone compound](docs/example_site.png)

![Example Site, Sublevel 1: Light Containment (west) and Heavy Containment (east), split by a checkpoint](docs/example_site_b1.png)

![Heavy Containment close up](docs/hcz.png)

![Observation glass: see-through panes into the lab](docs/glass.png)

![Build preview card: a live picture and stats of the option you hover or pick](docs/preview_door.png)

![Personnel office: hiring, wages and the daily budget](docs/staff_office.png)

![Modules: ready-made rooms placed with one click](docs/modules.png)

![Night on the surface: lamps keep their areas lit, staff asleep](docs/night.png)

![Staff Quarters and Break Room below the sublevel corridor](docs/quarters.png)

![Containment breach: SCP-049 loose, lockdown engaged, guards responding](docs/breach.png)

![An anomaly in its containment cell](docs/anomaly_cell.png)

![Close-up of rooms](docs/closeup.png)

![Furnished lab and office](docs/furniture.png)

![Furniture tool](docs/furniture_tool.png)

![Amazon Basin](docs/terrain_amazon.png) ![Pacific Atoll](docs/terrain_atoll.png) ![Siberian Tundra](docs/terrain_siberia.png) ![Yukon Boreal Forest](docs/terrain_yukon.png)

![Jungle canopy](docs/trees_jungle.png) ![Spruce forest](docs/trees_conifer.png) ![Palm grove](docs/trees_palm.png)

![Power map mode: cables, generators and powered devices](docs/power_view.png)

![Sublevel 1, lit by lamps and powered through the lift shafts](docs/underground.png)

![Sublevel 1 power network](docs/underground_power.png)

![Heavy-zone and light-zone walls, grating and tile floors](docs/underground_walls.png)

![Generator room](docs/generators.png)

![Generator close-up](docs/generator_closeup.png)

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
| `1`–`9`, `0` | Tools: Inspect, Floor, Wall, Door, Zones, Erase, Lift, Power, Furniture, Modules (also the pictogram buttons, hover for names) |
| `Q` / `E` | Cycle material / room type |
| Left drag | Build (floors and zones fill a rectangle; walls draw an outline or a line) |
| Right click / `Esc` | Cancel drag, back to Inspect (`Esc` again opens the pause menu) |
| `WASD` / arrows, middle-mouse drag | Pan (hold `Shift` to pan faster) |
| Mouse wheel | Zoom toward the cursor |
| `Ctrl+Z` | Undo |
| `Tab` | Cycle map mode: Build / Zones / Power |
| `PgUp` / `PgDn` | Switch level: Surface / Sublevel 1 |
| `7` | Lift tool (personnel / freight) |
| `8` | Power tool (cable / lamp / generator) |
| `9` | Furniture tool (pick an item from the picture buttons) |
| `R` | Rotate furniture or a module a quarter turn |
| `G` | Toggle grid |
| `T` | Open/close the Research window |
| `O` | Open/close the O5 Directives (goals, rewards, site events) |
| `M` | Open/close the Medical window (patients, X-ray); click anyone on the map for their medical file |
| `P` | Open/close the Personnel office (hire / dismiss staff) |
| `Space` | Pause / resume the simulation (building still works while paused) |
| `+` / `-` | Simulation speed: normal, fast, fastest |
| `L` | Lockdown: seal every door for everyone but security |
| `F3` | Show/hide the debug panel (when Debug mode is on in Settings) |
| `F5` | Save (in game) |

## Current features (v0.14)

**New in v0.14**
- **Foundation tool** (F): drag a rectangle to lay out a whole building at once, walls round the edge and floor inside, like a colony builder's "Building" tool. Six kinds: Concrete, Brick and Reinforced buildings, Laboratory, Containment Block and Office Building. Doors already in the edge stay; it's one undo step
- SCP-173, SCP-106, SCP-096 and SCP-049 redrawn with their own shapes (a concrete slab statue, a hunched figure melting into its puddle, a narrow pale figure with very long arms, a wide robed physician with a big hood) in the same style as the staff: chunky proportions, big heads, the same lighting, rim light, contact shadow and outline
- Realistic weapons: carbine with red-dot sight, LMG with box magazine and bipod, flamethrower with heat shield

![Foundation tool](docs/foundation.png)

![SCPs next to staff](docs/scps_with_staff.png)

**New in v0.13: new character art**
- Every person and every SCP redrawn as flat, outlined vector art in one style, a mix of the two colony-sim looks the game is inspired by (original designs): a big round head with dot eyes and brows resting on a short, wide bell-shaped body with no arms, one cool shadow tone and one highlight, a dark warm outline
- Personnel: four variants per role (skin tone, hair style and colour, beards, glasses), front, back and side views. D-Class with chest numbers and a stencilled D on the back; researchers in open lab coats with shirt, tie and ID badge; janitors in coveralls with caps; guards with visor helmets and SECURITY vests; engineers in hard hats and hi-vis vests; doctors in scrubs with stethoscopes, caps and masks; the Ethics Committee in suits; the five MTF units with their own gear
- SCPs: a crude concrete-and-rebar figure (173), a stooped decaying old man in a puddle of corrosion (106), a tall pale figure hiding its face (096), a robed beaked physician with a bag (049), the eye pods (131), a happy slime (999), the pill jar (500), a half-cat (529), the wood-and-brass clockworks (914) and the sealed delivery crate
- Faces are just two dots. Materials are procedural: woven cloth with folds, seams and wear, soft-shaded skin, hair with strands, hard plastic and metal for helmets, concrete for SCP-173. Lighting: a key light from the upper left (bodies shaded like cylinders, heads like spheres), a cool bounce light on the right edge, contact shadows, glossy helmets and hard hats, hair sheen; collars, zips, pockets, lapels, buttons and weapon details
- Generated by `tools/gen_people_svg.py` and `tools/gen_anomalies_svg.py` (needs `rsvg-convert`)

![Characters](docs/characters.png)

![SCPs](docs/scps.png)

**New in v0.12: Tesla Gates and Mobile Task Forces**
- **Tesla Gate** (replaces the Tesla Coil): a 3-tile gate you set across a corridor. Staff walk straight through it; a loose anomaly or a rioting D-Class that steps into it sets off a discharge between the two pylons. Anomalies are pinned for 2 s and hurt if bullets can hurt them; D-Class are badly burned and stop running. Then it needs 4 s to recharge
- **Mobile Task Forces**: the Foundation now picks a task force to fit the breach, and the squad actually comes on site. They arrive by the personnel lift, hunt the anomaly down (taking the lift between levels and walking through lockdown), hold it while they work, put it back in its cell and leave. The site pays their fee

  | Unit | Sent for | ETA | Fee | Squad |
  |---|---|---|---|---|
  | Epsilon-11 "Nine-Tailed Fox" | unidentified anomalies, anything without a specialist | 70 s | $4,000 | 4 |
  | Eta-10 "See No Evil" | anomalies you mustn't look at: SCP-173, SCP-096 | 60 s | $4,500 | 3 |
  | Beta-7 "Maz Hatters" | biological hazards: SCP-049 | 75 s | $4,500 | 4 |
  | Epsilon-9 "Fire Eaters" | SCP-106, driven back with flamethrowers | 80 s | $5,000 | 4 |
  | Nu-7 "Hammer Down" | a second breach while another is still going | 100 s | $9,000 | 6 |

  An anomaly needs at least two tests before the Foundation knows which specialists to send. Each unit has its own kit (v0.12.1: boots, knee pads, gloved hands on the weapon, magazine pouches, radios, unit tags and shoulder flashes): slate camouflage, a helmet with a night-vision mount, ear protection and two-lens goggles (Epsilon-11), blacked-out goggles under a white band (Eta-10), yellow hazmat suits with respirators (Beta-7), aluminised hoods, twin fuel tanks and flamethrowers (Epsilon-9), and olive camouflage with segmented heavy armour, pauldrons, a neck guard, a full face shield and a light machine gun (Nu-7). The Tesla Gate pylons now have capacitor banks, vent panels, status lights, insulator columns, amber beacons and ball electrodes. Click a breached anomaly to see which unit is coming and when. MTF Rapid Response research makes every unit 40% faster and 35% cheaper

![MTF Beta-7 holding SCP-049](docs/mtf.png)

![The five task forces: front, side and back](docs/mtf_units.png)

![Tesla Gate](docs/tesla.png)

**New in v0.11: the research tree**
- **31 projects in six branches** (Power, Engineering, Security, Medical, Containment, Facilities), laid out as a real tree in the Research window's Facility tab: lines run from every prerequisite to what it opens up, including across branches (Turbocharged Generators need Power Tool Kits; the Tesla Gate needs the Mega Generator; Automatic Lockdown needs Hydraulic Door Actuators; Class-A Amnestics need Analgesics)
- Hover a node for its details (what it does, what it unlocks, what it requires, what it leads to), click it, then **RESEARCH**. One project runs at a time; switching keeps the progress made so far
- **Unlocks new things**: Mega Generator, X-Ray Scanner, Operating Table, SCP-106 Containment Box and the **Tesla Gate** (see v0.12). Nodes that add something to the build menu are tagged NEW
- **Upgrades what exists**:
  - Power: Turbocharged Generators (+100% output instead of +50%), LED Lighting (lamps draw no power), Emergency Lighting (lamps keep a dim glow without power)
  - Engineering: Hydraulic Door Actuators (doors open 70% faster)
  - Security: Carbine Rifles (guards fire faster and do 50% more damage to anomalies), Body Armour (guards' wounds 40% less severe), Automatic Lockdown (the site seals itself on a breach and reopens when it's over), MTF Rapid Response (every task force 40% faster and 35% cheaper)
  - Medical: Analgesics (pain halved), Blood Bank (treated patients topped up to 80% blood), Recovery Ward Protocols (treated injuries heal 50% faster)
  - Containment: Special Containment Procedures (30% fewer breaches), Cognitive Test Batteries (anomaly tests 30% faster), Class-A Amnestics (D-Class riot half as often)
  - Facilities: Air Scrubbers (floors get dirty half as fast), Overseer Liaison Office (+20% daily grant), Recruitment Pipeline (hiring 25% cheaper)

![Facility research tree](docs/research_facility.png)

**v0.10.1: better looks**
- **X-ray** rebuilt as a real film: soft tissue, organs and every bone group are separate density layers (rendered by `tools/gen_xray.py`) that add up on a dark radiograph; lungs with vessel markings, dense heart and liver shadows, cortical bone walls and marrow, skull with orbits and teeth, a hooped ribcage, vertebrae, pelvis, hands and feet. Broken long bones are drawn in two pieces, out of line until they're set; set bones show a metal plate and screws; bullets show as bright metal fragments
- **Blood**: shaded splatter where people are shot or killed, glossy pools that spread under anyone bleeding out, and drip trails behind the wounded (`tools/gen_blood.py`). Janitors mop it up
- **Helicopter** and **Mega Generator** are now 3D renders (`tools/gen_vehicles.py`); the helicopter's main and tail rotors spin and blur in game, with a shadow that grows as it climbs

**New in v0.10: medicine, engineers, malfunctions, Ethics Committee**
- **Medical system**: everyone has a skeleton and organs. Injuries sit on a body part: fractures, gunshot wounds, cuts, bruises, burns, internal organ damage
  - A broken leg makes them slow, a broken arm ruins a guard's aim and weakens a D-Class's punches; pain, blood loss and brain or heart damage knock people out; too little blood, or a destroyed heart or brain, kills
  - Gunshots bleed and can break the bone or hit an organ behind it; untreated fractures never heal
  - **Medical window** (`M`, the MEDICAL button, or click anyone on the map): an X-ray of the patient with the bones and organs, cracks shown in broken bones (out of line until set, splinted after), damaged organs glowing red, wounds marked and numbered; blood, consciousness, moving, arms and pain bars and what they mean for the job; a list of everyone who is hurt
  - Fights: guards shoot escaping D-Class (and use the baton up close); rogue D-Class punch staff; a wounded escapee who can't run gives up; SCP-106 maims rather than always kills; slamming doors and generator repairs can hurt people too
- **Doctors** (new role): walk to the wounded, stop the bleeding, set and splint bones, dress wounds; patients then recover in a Medical Bay bed (three times as fast). Whether they also treat D-Class is a switch in the Medical window
  - Medical furniture: Medical Supply Cabinet (Medical Bays need one), **X-Ray Scanner** (doctors in that bay treat twice as fast) and **Operating Table** (organs only heal properly after surgery), both unlocked by research
- **Malfunctions and Engineers** (new role): doors jam shut, generators break down and lights blow. Broken things spark and show a warning sign; engineers walk over and repair them. Jammed cell doors make breaches much more likely. New **Engineering Workshop** room and module, Workbench and Tool Rack
- **Mega Generator** (unlocked by research): a 3x3 gas turbine plant with three times the output of a diesel generator, two spinning radiator fans and two smoking stacks
- **Research tree**: facility research no longer needs staff: click a project and it finishes on its own after a while. Six branches (Power, Engineering, Security, Medical, Facilities, Containment), each project unlocking the next: High-Output Generators -> Mega Generator -> Surge Protection, Maintenance Schedules -> Power Tool Kits -> Sealed Door Servos, Cameras -> Marksman Training, Field Medicine -> Diagnostic Imaging -> Trauma Surgery, ...
- **Ethics Committee visit** (replaces the O5 inspection): a helicopter lands on open ground, three committee members walk the site (down the lift to the sublevels too), noting concerns such as D-Class cells without toilets, wounded nobody is treating, filthy floors or broken rooms, then fly off and report: bonus or fine. A breach or a death while they're there ends the visit with a fine
- **Removed**: hunger, tiredness and the cafeteria event; the Employee role (Engineers and Doctors instead); SCP-682
- Hired D-Class are now delivered to D-Class cells (containment cells only if there are none); an anomaly no longer disappears when its cell loses power, it gets restless instead

**v0.9**


**Directives, site events, new anomalies**
- **O5 Directives** (`O` or the O5 button): goals from the O5 Council, three open at a time, each paid out when met: open your first rooms, receive and document anomalies, hire security, finish a research project, pass an inspection, drive a breach back with your own guards, keep a clean record for three days, fully document a Keter... Later directives stay classified until earlier ones are done. 14 in all, $2,000 to $15,000 each
- **Site events**, a few times a day:
  - *Power fluctuation*: generators run at half output for 45 s; overloaded networks go dark, and unpowered cell doors make breaches far more likely
  - *D-Class unrest*: several D-Class rush the guards and try to escape at once
  - *Budget surplus* and *staff transfer* (a free Researcher, Guard, Engineer or Doctor); *Ethics Committee visit* (see v0.10)
  - Running events show in the Directives window; new sounds for good news and warnings
- **SCP-529 "Josie the Half-Cat"** (Safe): a grey tabby whose back half simply isn't there. Wanders its pen
- Model sheet and lineup tools: `tools/make_sheet.py`, `tools/make_lineup.py`

**v0.8**


**Old-school menus**
- Main menu, New Game and startup screens restyled after classic indie horror menus: plain black, grey worn-metal buttons with a bevelled frame, white typewriter text, and a dark, grainy, flickering picture of an anomaly standing in a pool of light
- A **loading screen** when a game starts: a picture of an SCP and a few lines about it, "LOADING - xx %" over a bar of white blocks, then "PRESS ANY KEY TO CONTINUE". The game loads in the background
- Startup shows the Foundation logo, a content note and a loading bar, then the menu
- Menu art and buttons are rendered by `tools/gen_menu_art.py` from the anomaly models

**v0.7**

**New in v0.7**
- **Build menu as a list**: choosing a build tool opens a tidy list on the left, sorted into categories (Basic / Light Containment / Heavy Containment / Entrance Zone walls; Office / Research / Security / Cells / Staff furniture; D-Class / Containment / Research & Admin / Staff / Utility modules ...). Each row has a thumbnail (the item's picture, a floor plan for modules, or its colour), name and price; hover a row to see it on the preview card
- **Full Example Site**: a walled surface compound with a main gate and access road, and a long Entrance Zone corridor of offices, labs, security, medical, break rooms, quarters and generator rooms; underground, Light and Heavy Containment split by a security checkpoint, with D-Class blocks, seven containment cells, labs and staff rooms. 42 rooms, all operational, 25 staff, anomalies in the cells. Built with modules
- **Transparent observation glass**: glass walls show the room behind them through tinted panes with mullions and a sill (and the floor through north-south panes); glass no longer casts a wall shadow
- **Better anomaly models** (all SCPs remodelled; model sheets in docs/scp*_sheet.png, lineup in docs/scp_lineup.png): bump-mapped surfaces (pitted concrete, wrinkled skin, cloth weave), a rim light, SCP-173 redesigned as our own original figure: a slender cast-concrete body with half its chest broken away to show a rusty rebar cage, a bare-rebar right arm with clinging concrete lumps, a long hanging left arm, a small tilted head with a sprayed red ring for a face, SCP-106 remodelled as a stooped, emaciated, near-naked old man with wet, rotting near-black skin, clawed fingers, deep-set eyes and an open mouth, dripping black corrosion into a glossy puddle; SCP-049 remodelled in a heavy folded black robe, cape and hood, cracked porcelain beak mask with brass-rimmed lenses, gloves, belt and doctor's bag, SCP-096 remodelled: about 2.4 m tall and starved, ribs showing, arms hanging past its knees, huge reddened long-fingered hands, jaw hanging open

**v0.6**

**v0.6: night** (hunger and sleep were removed again in v0.10)
- Staff get **hungry** and **tired** over the day. Hungry staff go to a vending machine or a table to eat; tired staff go to bed in **Staff Quarters** (new room: needs cots), or nap on a sofa if there is none. D-Class have their meals brought to the cell and sleep on their cot at night
- Hungry or exhausted staff work slower and walk slower; sleeping researchers don't run tests and sleeping employees don't research. Hover someone for their hunger, energy and work rate; Site Status shows how many are resting, hungry or exhausted
- **Day and night** on the surface: it gets dark and blue from dusk (about 21:00) to dawn (about 06:00); lamps keep their areas lit. At night staff turn in earlier
- People lie down to sleep, with a little Z
- New modules: **Staff Quarters** (four cots, lockers); the Break Room is where staff eat
- The Example Site now has a Generator Room, a Break Room and Staff Quarters on Sublevel 1, built from modules

**v0.5**

**New in v0.5: Modules** (tool `0`)
- Ready-made rooms, Prison Architect style: pick one, see it on the preview card, and click once to build the whole thing: floor, walls, door, zone, lamps, furniture and an internal cable
- D-Class Cell, D-Class Cell Block (two cells), Containment Cell, Humanoid Containment, Heavy Containment Cell, SCP-106 Containment (after the box is researched), Research Lab, Office, Security Post, Medical Bay, Break Room, Generator Room
- Every module meets its room requirements out of the box; it only needs power. Its cable runs from a stub just outside the door to the door and every lamp and device inside, so one cable from your network to the stub powers the room. The Generator Room powers whatever you link to its stub
- `R` rotates a module; the ghost on the map is drawn as a blueprint (walls, doors, lamps, furniture). If anything is in the way (rock, water, a lift, a generator) the whole footprint turns red and nothing is built
- A module is one undo step

**v0.4**

**New in v0.4: anomalies on the map and containment breaches**
- Every anomaly the site receives now sits in its own operational Containment Cell, drawn in the same simple style as the staff (hover it with Inspect for its class, status and how secure its cell is)
- Euclid and Keter anomalies can **breach**. The odds go up sharply when the cell door has no power or there is no door, and when the cell is dark; a guard nearby calms things down. Exposure tests can also set them off
- A breached anomaly hunts the nearest person on its level. Everyone except guards runs away; guards move in, keep their distance and open fire
  - **SCP-173** only moves while nobody can see it, and then very fast. Bullets do nothing
  - **SCP-106** is slow but walks straight through walls. Enough fire drives it back. A cell with the SCP-106 Containment Box (Facility Research) never breaches
  - **SCP-096** stays calm until someone sees its face (the exposure test), then goes through any door to reach that one person
  - **SCP-049** is slow and can be shot down
- **Mobile Task Force Epsilon-11** arrives about 70 seconds into a breach and recontains whatever is still loose, for $4,000
- **Lockdown** (`L` or the LOCKDOWN button) seals every door for everyone but security. Most anomalies can't get through a sealed door (106 and 096 don't care), but neither can your staff
- Alarm: a red banner, a pulsing red edge on the screen and a siren in the ambience
- Anomalies are realistic 3D models (original designs based on the written descriptions), rendered to sprites by a small signed-distance-field renderer with soft shadows, ambient occlusion, skin and gloss shading (`tools/sdf.py`, `tools/gen_anomalies.py`)

**v0.3**

**New in v0.3**
- **Build preview card** (bottom right): pick or hover any floor, wall, door, lift, power item, zone or furniture and a live picture of it appears, rendered by the real game renderer on a small sample room, with its cost, size, strength, power use and a description. Furniture previews follow `R` rotation
- **Example Site** in the main menu: a ready-made, two-level, powered and furnished site in the Swiss Alps with a starting crew, D-Class below and anomalies waiting to be researched
- **Day clock and simulation speed**: the top bar shows the day and time; pause (`Space`), normal, fast and fastest (`+`/`-` or the buttons). People, research and the clock all follow the speed; building is always allowed
- **Budget**: at midnight the Foundation pays a grant ($1,500 base, +$120 per operational room, +$250 per anomaly held, +$900 per fully documented anomaly) and the site pays its wages. The day's report shows in the message line and the Personnel office. Negative funds draw the O5 Council's attention
- **Personnel office** (`P` or STAFF): hire and dismiss D-Class, Researchers, Janitors, Security Guards, Engineers and Doctors, each with a hiring fee and a daily wage. New staff arrive by the surface personnel lift (or the nearest floor); D-Class are delivered to a containment cell, preferring one with a cot

**Look and feel**
- Bleak terminal-style menus: bone-white text on near-black, warning red, hazard stripes
- In-game HUD in an old survival-horror style: see-through black boxes with thin white borders, typewriter messages that fade out, segmented power and room meters (bottom left), a floating pictogram toolbar, and the odd signal-loss glitch
- Startup boot sequence (any key skips), fades between screens
- Film grain, scanlines, vignette and failing-light flicker over everything (toggle in Settings)
- Procedural sound, no audio files: facility hum, ventilation rumble, distant metallic thuds, terminal blips on buttons

**Menus**
- Main menu: New Facility, Example Site, Load Save, Settings, Exit
- New Facility: world map with 7 site locations, each with its own budget, map size and terrain, plus a terrain survey preview you can reroll
- Load Save: one save slot per site name, with delete
- Settings (saved to `user://settings.cfg`): fullscreen, VSync, volume, camera pan speed, edge scrolling, grid
- Pause menu (`Esc`): resume, save, settings, exit to menu (warns about unsaved changes), quit

**Locations**

| Site | Difficulty | Budget | Terrain |
|---|---|---|---|
| Nevada Desert | Easy | $100,000 | Open desert, a few outcrops, 120×80 |
| Swiss Alps | Normal | $100,000 | Lots of granite to blast, small lakes |
| Scottish Highlands | Normal | $100,000 | Boulders and lochs |
| Pacific Atoll | Normal | $100,000 | Small island surrounded by ocean |
| Yukon Boreal Forest | Normal | $100,000 | Spruce forest and cold lakes |
| Siberian Tundra | Hard | $100,000 | Huge map, ice ridges, frozen lakes |
| Amazon Basin | Hard | $100,000 | Dense jungle and a river |
| Antarctic Ice Shelf | Extreme | $100,000 | Pressure ridges, brutal conditions |

Obstacles block building until you clear them with **Erase → Clear** ($40 per tile). Water can't be built on.

**Levels**
- Every site has a **Surface** and an underground **Sublevel 1**, the same size and aligned
- The sublevel starts as solid bedrock. Building floors or walls digs it out automatically ($30 per tile), or use Erase → Excavate
- **Lifts** (tool `7`) are placed on every level at once:
  - **Personnel Lift** (2×2, $2,500): staff travel. Underground rooms need a powered one
  - **Freight Lift** (3×3, $6,000): anomalies and materials. Underground containment cells need a powered one
- Switch levels with `PgUp`/`PgDn` or the level buttons in the toolbar

**Personnel** (first version, spawned from the debug panel for now)
- Outfits follow the SCP:CB look: D-Class in ochre button shirts, Researchers in white suit jackets with a tie and pinstripe trousers, Janitors in light-blue work shirts, Guards in white fatigues with a black vest, grey-green shoulder and knee pads and a wide yellow-green visor
- **D-Class**: stay in their D-Class cell (pacing, lying on the cot, using the toilet). They can't open any door
- **Researchers**: work at lab benches, computers and desks in labs and offices, and take breaks at vending machines and water coolers. Open standard, keycard and containment doors
- **Janitors**: wander the facility mopping floors (the wet patches dry after a while). Open standard and keycard doors
- **Engineers**: navy coveralls, hi-vis vest, yellow hard hat and a tool belt. Repair broken doors, generators and lights; wait in the Engineering Workshop
- **Doctors**: scrubs, stethoscope, surgical cap or mask. Treat the wounded and send them to a Medical Bay bed to recover
- **Security Guards**: patrol between doors and man control consoles in security posts. Open every door
- Everyone finds their own way around walls and furniture. Doors only open when powered, and slide open as people walk through
- Hover over someone (Inspect tool) for their personnel file: name, role, current activity and door access

**Jobs**
- **Security Guards** shoot rogue D-Class on sight (line of sight, about 8 tiles) and sprint after ones they can't see
- **D-Class** occasionally go rogue: they force standard, keycard and security doors and run for the edge of the map. A red marker shows who
- **Janitors** clean the floors: tiles get dirty where people walk (faster in D-Class cells) and janitors go for the dirtiest spots nearby
- Facility research runs on its own once started (see v0.10)

**Research** (`T` or the RESEARCH button)
- **SCP Research**: every operational Containment Cell brings an unknown anomaly to the site. Researchers run tests on it (Observation, Material Analysis, D-Class Exposure, Interview), and each test uncovers part of the redacted file. After two tests you learn its designation and class; after all four, the full file and containment procedures. More researchers work faster. Exposure tests need a D-Class and can kill them or make them go rogue
- **Facility Research**: projects that employees work on: High-Output Generators (+50% power), Motion-Tracked Cameras (guards see farther), Industrial Floor Cleaner (janitors clean a wider area) and the SCP-106 Containment Box (needs SCP-106 fully documented; unlocks the box in the Furniture tool)
- Anomaly summaries are paraphrased from the SCP Wiki, licensed CC BY-SA 3.0

![SCP research](docs/research.png)
![Escaped D-Class pursued by a guard](docs/combat.png)

**Debug mode** (Settings > Debug): shows a debug panel in game (`F3` hides it) to set or add funds and spawn personnel. Events: make a D-Class go rogue, deliver an unknown SCP, dirty the floors. Pick a role and click the map; shift-click places several, right-click stops.

![Personnel at work](docs/personnel.png)

![Personnel file and debug panel](docs/personnel_zoom.png)

**Electricity**
- **Generators** (2×2, $4,000) produce 40 power for the cable network they touch
- **Cables** ($3/tile) run under floors and through walls. Drag to lay an L-shaped run. A cable on a lift shaft tile on two levels carries power between them
- Everything electric draws power: lamps 1, doors 1–3, containment gates 6, personnel lifts 8, freight lifts 15. A device is connected when a cable is on it or next to it
- If a network needs more than its generators supply, it **overloads** and everything on it switches off
- **Lamps** ($40) light the area around them (the fittings are drawn faintly in the normal view and fully in the Power view); light stops at walls and doors. Enclosed rooms and everything underground are dark without them, and rooms flag "Too dark"
- **Power map mode** shows cables (green powered, red overloaded, amber no generator) and a mark on every device
- **Wall lights** ($60) mount on a wall face (a wall with open floor below it) and throw a warm fan of light onto the floor in front. Cable them like any other device

**Walls** (strength in brackets, used by room rules)
- General: Brick (1), Concrete (2), Observation Glass (2), Steel Bulkhead (3), Reinforced (4)
- Entrance Zone: EZ Office Wall (1, wallpaper over wood panelling), EZ Wall (2, warm plaster with a wooden rail and light strip)
- Light Containment Zone: LCZ Panel Wall (2, white enamel with a black band), LCZ Lab Wall (2, white and grey with a blue stripe), Clean Tile (2)
- Heavy Containment Zone: HCZ Pipe Wall (3, dark concrete lined with pipes), HCZ Blast Wall (4, bolted armour plate over a hazard-striped kickplate)

**Floors**: concrete, clean tile, LCZ vinyl, office carpet, EZ terrazzo, steel grating, HCZ concrete (with drains), reinforced

**Furniture** (tool `9`, `R` rotates): desk, office chair, computer, filing cabinet, table, sofa, potted plant, water cooler, vending machine, locker, cot, toilet, medical bed, lab bench, server rack, control console, shelving, supply crate, hazard barrel. Computers, server racks, vending machines and consoles use power and light up when connected.

**Build mode**

- 100×70 tile site with floors, walls and doors (standard, security, blast door)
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
| Containment Cell | 9 | Reinforced | Reinforced (4) | Containment Gate (3 wide) |
| D-Class Cell | 4 | any | strength 2+ | Heavy Security+ |
| Office | 9 | any | any wall | Standard+ |
| Research Lab | 16 | Clean Tile | strength 2+ | Keycard+ |
| Security Post | 6 | any | strength 2+ | Keycard+ |
| Medical Bay | 12 | Clean Tile | any wall | Standard+ |
| Storage | 4 | any | any wall | Standard+ |

Enclosed rooms (and everything underground) also need powered doors and lamp light.

Some rooms also need furniture: Office (desk, computer and chair), D-Class Cell (cot), Research Lab (lab bench and computer), Security Post (control console), Medical Bay (medical bed), Storage (shelving or crates).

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
tools/gen_terrain.py      regenerates the grass, sand, snow, soil, rock and foliage textures
tools/gen_icons.py        regenerates the HUD pictograms in assets/icons/
tools/gen_people.py       regenerates the personnel sprites in assets/people/
tools/gen_objects.py      regenerates the furniture sprites (3D models drawn slightly from the front, one sprite per rotation)
tools/gen_furniture.py    regenerates the ceiling and wall lamp sprites and light glows
scripts/defs.gd           all static data: tiles, costs, colors, room rules
scripts/facility.gd       one level's grid data, room detection and validation, save format
scripts/power_grid.gd     electricity networks, overloads and lamp lighting
scripts/game.gd           main controller: tools, build planning, money, undo, save/load
scripts/world_view.gd     renders the facility (feeds the shader, draws doors/labels)
shaders/facility.gdshader procedural terrain, water, floors, walls, shadows
scripts/overlay.gd        draws build previews and the hover cursor
scripts/facility_camera.gd  pan/zoom camera
scripts/hud.gd            UI, built in code (toolbar, preview card, clock and speed controls)
scripts/ui/build_preview.gd  live preview of a build option (a WorldView on a tiny sample facility)
scripts/ui/staff_panel.gd    Personnel office window
scripts/modules.gd        ready-made rooms (Modules tool): layouts, rotation, planning through the normal build tools
scripts/containment.gd    anomalies on the map: placement in cells, breach odds, hunting, MTF, lockdown
tools/gen_anomalies.py    renders the anomaly sprites in assets/anomalies/ (3D SDF models, tools/sdf.py)
scripts/example_site.gd   the ready-made Example Site (also used by tests/screenshot.gd)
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
- [x] Personnel and freight lifts, 9 wall types, 5 floor types, 3-wide containment gates
- [x] Electricity: generators, cables, lamps, overloads, lighting, Power map mode
- [x] Staff and D-class agents with pathfinding through doors
- [x] Hiring, wages, daily Foundation grant, day clock and simulation speed
- [x] Example site, build preview cards
- [ ] Needs and schedules (sleep, food, shifts)
- [x] SCPs on the map: containment requirements, breach conditions, breach events, MTF, lockdown
- [x] Furniture/objects (containment equipment, desks, beds)
- [x] Funding from O5 Council based on research output and containment record
- [x] Procedural shader graphics: natural terrain, animated water, lit rocks/trees/ice, textured floors, walls with shadows
- [x] Terminal-style UI, boot sequence, screen effects, procedural ambience
- [x] Furniture and character sprites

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
