# GSRTC Vishwamitri bus: ETS2 drivable bus kit

This kit turns the GSRTC Ashok Leyland "Vishwamitri" Deluxe Express into a drivable vehicle for **Euro Truck Simulator 2 (1.62)**.
In ETS2 a drivable bus is set up as a "truck" with no fifth wheel. It is sold at the modded-vehicle dealer under the brand **Ashok Leyland**.

```
gsrtc_bus_kit/
├── mod_src/                    ← the mod itself (becomes the .scs)
│   ├── manifest.sii, description.txt, mod_icon.jpg
│   ├── def/vehicle/truck/ashokleyland.vishwamitri/
│   │   ├── chassis/bus_4x2.sii         Viking 4x2, 5639 mm wheelbase, 55 seats, 239 L + 24 L DEF
│   │   ├── cabin/bus_front.sii         body/driver area
│   │   ├── engine/h6_197.sii           147 kW @ 2400 rpm, 700 Nm @ 1200-1900 rpm (H-series iGen6 BS6)
│   │   └── transmission/al_6s_manual.sii  6-speed overdrive, 80 km/h at ~1650 rpm
│   └── vehicle/truck/ashokleyland_vishwamitri/
│       ├── gsrtc_livery.tga                  clean body texture (4096², RGBA: alpha = specular mask)
│       ├── gsrtc_livery_weathered.tga        "in service" version (4096², RGBA)
│       ├── gsrtc_livery_nmap.tga             normal map: seams, rivets, stripe edges, orange peel
│       └── gsrtc_livery_weathered_nmap.tga   adds dents, chips, scratches, mud
├── blender/
│   ├── build_bus_body.py       builds the detailed model (v2), can also render previews
│   └── bus_body.blend          NOT included in v5: build it with the command in Step 4
├── textures/
│   ├── gsrtc_livery*.png       4096² masters (clean, weathered, spec, height, normal maps)
│   └── livery_template_guides.png  shows which part of the image goes where
├── tools/
│   ├── pull_vanilla.py         borrows cameras, sounds, wheels, interior and dealer entry from a stock truck
│   ├── make_livery.py          regenerates all livery textures (PNG masters + the .tga in mod_src)
│   ├── build_scs.py            checks the mod and packs/installs the .scs
│   └── fonts/                  Noto Sans Gujarati + DejaVu (both free licences)
└── preview/                    renders of the model
```

## After cloning from GitHub (do this first)

The four game textures (`.tga`, 48-64 MB each) are not stored in git. Rebuild them from the PNG masters in `textures/`:
```bat
pip install pillow
python tools\make_tga.py
```
This writes byte-identical copies of the original files into `mod_src/vehicle/truck/ashokleyland_vishwamitri/`.
Run it again whenever you edit a livery PNG.

## Which Blender to install (important)

Use **Blender 4.5 LTS**. The official SCS Blender Tools 2.4.1 only support Blender 3.2-3.6. The community update
unofficial SCS Blender Tools by Michaleczeq support newer Blender. For **Blender 4.5 use Update (v7)**
(github.com/Michaleczeq/BlenderTools/releases/v2.4.1.7); v8 and v9 are for Blender 5.0+. `build_bus_body.py` is tested headless on Blender 4.5 LTS and 5.3.
Keep the render engine on EEVEE in `bus_body.blend`: the tools' maintainer reports that Cycles in the same file
causes errors in the add-on. The script's `--render` option runs Cycles separately, so it is safe.
New to Blender? Follow the beginner guide linked in `START_HERE.md`.

## v7 changes: matched to the reference photo

| Area | Now (as on the real bus) | Before |
|---|---|---|
| Windscreen | One wide pane wrapping into rounded front corners, in one black frame with the destination board | Split screen with a centre post, square corners |
| Front | Teardrop black pods (one big + one small round lamp each), round centre badge, ASHOK LEYLAND lettering, air slot, black lower band | Twin chrome headlamps, chrome grille |
| Bumper | Body-coloured blue, yellow plate, twin fog lamps + amber indicator each side, light lip | Big black bumper |
| Door | Behind the front wheel (2.80-3.62 m from the front); one wide window over the wheel, then 7 windows | At the very front |
| Windows | Black frames, sliding sashes, three horizontal guard bars, dark tint | Aluminium frames, light tint |
| Side livery | Straight orange line, white sweep rising to a crest behind the door, navy swoosh, white lower rear with 5 luggage lockers, GSRTC under the first window | Long white/orange wave from front to rear, rivet panels, tape |
| Seats | Still 55: 3-seat benches on the right; on the door side 1 row ahead of the door and 9 behind it | 3+2 rows straight through the door area |

New camera: `--view photo` renders from the same angle as the reference photo.

## v6 changes (review of v5)

| Fix | Why |
|---|---|
| Seating is now 3+2: 10 rows + a back row of 5 = **55 seats** | v5 modelled 2+2 (49 seats) while the bus, the chassis file and the livery all say 55 |
| Window glass uses a thin-glass preview material, and every pane faces outward | Refractive single-sheet glass smeared a white haze over the interior; inward-facing panes mirrored the sky |
| Darker cabin panels | The interior washed out through the windows |
| Preview wheels at the published tracks (front 1963 mm, rear 1816 mm) | Old v2 positions |
| `--device auto/optix/cuda/cpu`: renders use the RTX card through OptiX | The previews rendered on the CPU only |
| Blender 3.6 input-name fallbacks | So the script also runs in the Blender version the official tools support (untested: no 3.6 build available to the reviewer) |
| `make_livery.py` stops if Pillow has no libraqm | Without it the Gujarati conjuncts render wrong; the shipped textures are already correct |



| Part | Status |
|---|---|
| Engine, gearbox, chassis physics, fuel, seats | ✅ written (`.sii`) |
| Detailed body (v2, real Viking 11 m dimensions): see the table below | ✅ `build_bus_body.py` (build the `.blend` in Step 4) |
| GSRTC livery (v3): Gujarati boards, markings, reflective tape, seams, rivets, specular mask, weathered version | ✅ textures + normal maps + UVs |
| Cameras, sounds, tyres/wheels, dealer entry, interior | ⚙️ `pull_vanilla.py` copies these from a stock truck in **your** game version |
| SCS materials, model locators, export to `.pmd` | ⛏ you do this in Blender (step 4) |
| Emblems, ETS2 lamp shaders, LODs, own driver's cab | 🎨 your polish (step 7) |

The game's file formats change with updates (1.61, for example, changed the `info[]` order in `data.sii`; 1.62 extends the Improved Material System to more interiors). That is why the version-dependent parts are copied from your own installed game instead of being hard-coded here.

### What the v2 model contains

| Area | Detail |
|---|---|
| Body shell | Hollow (you can see in through the windows), crowned roof, sides that lean slightly inward above the windows, real window openings with rubber seals, rubber flares on the wheel arches, skirt rubber strip, rain gutters, mud flaps, door step, two roof hatches, roof marker lamps |
| Windows | Tinted glass, aluminium sliding-window frames, split windscreen, glass cover over the destination board, Gujarati route board (કલોલ - હિંમતનગર) behind the windscreen |
| Front | Twin round headlamps with chrome rims and reflectors, wrap-around indicators, chrome grille slats, fog lamps, shaped bumper with plate holder and tow hooks, wipers, tall mirrors on curved tube arms |
| Rear | Red/amber/white tail-lamp stacks, bumper, emergency-exit outline |
| Inside | Floor, 55 seats in 3+2 rows (10 rows plus a 5-seat back row) with white headrest covers, driver seat on the right, steering wheel, dashboard, engine cover, luggage racks |
| Textures (v3) | **Clean:** panel seams and rivets, raised stripe edges, orange-peel paint, slightly different tone per panel, soft shadow in gaps and recesses, specular mask (paint glossy, rubber matte). Markings: registration on both sides and a black-on-yellow plate at the rear, seating capacity and depot, fuel label (ડીઝલ / DIESEL), emergency-exit plates, segmented reflective tape (white front, yellow sides, red rear), ASHOK LEYLAND lettering, hinges and handle on the rear exit, glare on the destination-board glass. **Weathered:** sun-faded roof and upper body, paint chips (primer, bare metal, rust), scrape scratches, rust running from rivets and the lower seam, road dust with rain-washed streaks, mud splatter behind the wheels, a torn poster and glue residue, hand smudges by the door, grit on the front, droppings and gutter dirt on the roof, dents in the normal map |
| Size | About 32,000 triangles, which is fine for a player vehicle in ETS2 |

To make preview renders yourself, use Blender 4.2 or newer:
```bat
cd blender
blender -b -P build_bus_body.py -- --render front.png --view front34
blender -b -P build_bus_body.py -- --render dusty.png --view low --weathered
```
Available views: `front34`, `low`, `side`, `rear34`. Add `--samples 128` for a cleaner image.

---

## Real-world data used (v5)

GSRTC's order from Ashok Leyland (2023) is for 55-seater, 11-metre fully built BS VI diesel buses with the 147 kW (197 hp) H-series engine. The specs below are the published Ashok Leyland Viking figures for that engine and the 5639 mm wheelbase.

| Item | Value | Where it is used |
|---|---|---|
| Engine | H-series 6-cyl CRS iGen6, 5660 cc, 147 kW @ 2400 rpm, 700 Nm @ 1200-1900 rpm | `engine/h6_197.sii` torque curve |
| Gearbox | 6-speed synchromesh overdrive, cable shift; ratios not published | `transmission/al_6s_manual.sii` (estimated ratios) |
| Gradeability / max speed | 20 % / 80 km/h | checked against the gearing; cruise at 80 km/h in game |
| Dimensions | 11187 mm overall, 5639 mm wheelbase, front overhang 2265 mm, rear overhang 3283 mm | `build_bus_body.py`, `make_livery.py`, wheel locators |
| Tracks | front 1963 mm, rear 1816 mm | wheel locators |
| Tyres | 295/80 R22.5 | gearing check (ETS2 uses the donor's tyres) |
| GVW | 16 200 kg | gradeability check |
| Tanks | diesel 185 / 239 / 350 L, DEF 24 L | `chassis/bus_4x2.sii` (239 L) |
| Not published | kerb weight, gear ratios, turning circle | estimates in the `.sii` files |

**Livery colours were not verified.** The text sources found do not describe the GSRTC livery, so the colour scheme is unchanged.

**Name check:** on Wikipedia's GSRTC page, "Vishwamitri" is the name of GSRTC's Vadodara division, not a bus model. "Deluxe Express" is a GSRTC service class. The kit keeps the name so existing paths stay valid.

## ETS2 Coaches DLC (released 12 November 2026)

ETS2 now has official coaches with passenger jobs (Coaches DLC, game version 1.62). This kit defines the bus as a **truck**, so in game it does cargo jobs only. The DLC's definition format is not documented in any source found, so Coaches compatibility is not implemented. `pull_vanilla.py --list` also lists vehicles outside `def/vehicle/truck` (for example from an extracted DLC archive) so you can see where the DLC keeps its coaches.

## Step 1: Install the tools (one time)

1. **Blender**: use the version that the latest SCS Blender Tools release supports (the release notes list it).
2. **SCS Blender Tools**: get them from github.com/SCSSoftware/BlenderTools/releases. Copy `addon/io_scs_tools` into Blender's `scripts/addons` folder, then enable it under Preferences → Add-ons.
3. **Conversion Tools**: download them from the SCS Modding Wiki (*Tutorials → Beginners → Simple cube → 1*). In Blender, set the tools' path in the SCS Global Settings panel.
4. **SCS Extractor** (on the SCS Modding Wiki): unpacks the game archives.
5. **converter_pix** (a community tool): converts stock models back to `.pim` so Blender can import them. You need it to copy locators from the donor truck.
6. **Python 3.10+** with Pillow (`pip install pillow`) for the scripts in `tools/`.

> New to SCS modding? Do the wiki's 15-minute "Simple cube" tutorial first. It teaches the export → convert → test loop you'll repeat many times here.

## Step 2: Extract the game data

Use SCS Extractor to unpack **`def.scs`** and the **`base*.scs`** packages from the ETS2 install folder into one folder, for example `C:\ets2_extracted`.

## Step 3: Borrow the stock parts

```bat
cd gsrtc_bus_kit\tools
python pull_vanilla.py --base C:\ets2_extracted --list
python pull_vanilla.py --base C:\ets2_extracted --donor renault.t
```
Pick a **4x2** stock truck from the list as the donor. The script then:
- writes `data.sii` (cameras and fallback rules) with brand "Ashok Leyland" and model "Vishwamitri (GSRTC)"
- copies the interior, head lights, sounds and default paint job
- fills every `// @@DONOR_LINES…@@` line in the bus files with the donor's engine, horn and air-brake sounds and its icons
- creates `def/vehicle/truck_dealer/ashokleyland/vishwamitri_std.sii`, which keeps the donor's tyres and wheels and drops accessories that only fit the donor

Afterwards, open `data.sii` and compare the `info[]` lines with the **accessory_truck_data** page on the wiki, because 1.61 changed their order and 1.62 kept building on it. After every game update, re-run the script with `--force`.

## Step 4: Finish the model in Blender

First build the model (v5 changed the dimensions, so the old `.blend` was removed):
```bat
blender -b -P blender\build_bus_body.py -- --tex textures --blend blender\bus_body.blend
```
Then open `blender/bus_body.blend`. The `bus_export` collection is the model. **Never export `PREVIEW_ONLY`** (it holds the preview wheels and ground).

1. **Check orientation.** Convert the donor's chassis model (`vehicle/truck/<donor>/…`) to `.pim` with converter_pix and import it with SCS Tools. The bus faces −Y and its origin is the ground under the rear axle. If the donor faces the other way, rotate `bus_export` 180° around Z.
2. **SCS Project Base Path** = the `mod_src` folder.
3. **Create an SCS Root** for `bus_export`, named `bus`. Set up these **parts**:
   - `chassis`: bus_body, bus_body_trim, bus_body_chrome, bus_front_*, bus_rear_*, bus_lamps_*, bus_marker_lamps, bus_interior, plus the locators below
   - `cabin`: bus_glass, bus_window_frames, bus_route_board, bus_mirrors and the mirror arms

   And these **variants** (the names must match the `.sii` files):
   - `chassis_4x2`: contains the `chassis` part
   - `cabin_std`: contains the `cabin` part
4. **Assign SCS materials.** Each Blender material needs an SCS shader set in the SCS Material panel. For anything not listed here, copy the settings from the donor truck's matching material:

   | Blender material | SCS shader | Texture / notes |
   |---|---|---|
   | `gsrtc_body` | `eut2.dif.spec`, with the normal-map flavour if your Tools version offers it | `gsrtc_livery.tga` (or `_weathered`); its alpha channel is the specular mask. Normal map: `gsrtc_livery_nmap.tga` (or `gsrtc_livery_weathered_nmap.tga` with the weathered texture) |
   | `bus_glass` | the donor's window-glass shader | tint it slightly darker |
   | `chrome`, `aluminium`, `mirror_glass` | the donor's chrome material | uses environment reflection |
   | `lamp_lens`, `lamp_amber`, `lamp_red` | the donor's lamp shader | lamps light up through the lamp locators |
   | `rubber_seal`, `black_plastic`, `tyre_rubber` | `eut2.dif` | plain dark texture |
   | `seat_fabric`, `headrest_cloth`, `floor_vinyl`, `interior_panel` | `eut2.dif` | small solid-colour textures |

   If the panel-seam bumps look inverted in game, flip the green channel of `gsrtc_livery_nmap.tga`.
5. **Copy the locators from the donor chassis** into the `chassis` part:
   - **wheel locators**: rear axle at y = 0 (same as the donor), front axle at **y = −5.639** (the Viking wheelbase). Track widths: front wheels at x = ±0.98 m (1963 mm track), rear dual-wheel centres at x = ±0.91 m (1816 mm track)
   - light locators (head, tail, brake, blinker, reverse): put them in front of the 3D lamps (headlamps at z ≈ 1.03 m, tail stacks at the rear corners)
   - exhaust, mirror and camera locators
6. **Make a simple collision** (a box around the body) for `bus.pmc`. SCS Tools has collision locators for this.
7. **Interior:** the donor interior is in use for now. Import its `.pim`, then position the bus front around it so the driver sits behind the windscreen. Indian buses are right-hand drive: if you want that, set up the `cabin_std_uk` variant and enable `variant_uk` in `cabin/bus_front.sii`.
8. **Export** to `mod_src/vehicle/truck/ashokleyland_vishwamitri/` and run **Conversion Tools**. You should get `bus.pmd`, `bus.pmg`, `bus.pmc` and the converted textures.

Changed the body dimensions? Edit the numbers at the top of `build_bus_body.py` **and** `tools/make_livery.py` together, then re-run both scripts:
```bat
python tools\make_livery.py          REM also refreshes the .tga in mod_src (--tga-size 2048 for smaller files)
blender -b -P blender\build_bus_body.py -- --tex textures --blend blender\bus_body.blend
```
The passenger seats are inside the chassis part. If they clash with the donor's driver interior, hide the driver seat, steering wheel and dashboard (at the front of `bus_interior`) until you build your own cab.

## Step 5: Check, build and install

```bat
cd tools
python build_scs.py --check
python build_scs.py --install "%USERPROFILE%\Documents\Euro Truck Simulator 2\mod"
```
Alternatively, use the Conversion Helper's **Convert & Pack** in Blender. It converts the whole `mod_src` folder (models, `.sii` files, textures) and writes the `.scs` straight into the mod folder. In that case use `build_scs.py --check` only as a pre-flight check.
`--check` lists everything still missing. Right now it reports the model files, `data.sii` and the dealer entry; Steps 3 and 4 create those.

## Step 6: Test in game

1. Enable **GSRTC Vishwamitri Deluxe Express** in the Mod Manager.
2. Open the **modded-vehicle dealer** from the world map, choose Ashok Leyland, and buy the bus.
3. If something is wrong, open `Documents\Euro Truck Simulator 2\game.log.txt` and search for `ashokleyland`. Each `<ERROR>` line names the file and the attribute at fault.
4. Turn on the developer console (`uset g_developer 1` and `uset g_console 1` in `config.cfg`) so you can reload and look around.

## Step 7: Polish

- **Livery:** to change the route, registration, depot or seating text, edit `ROUTE`, `REG`, `DEPOT` and `SEATS` at the top of `tools/make_livery.py` and re-run it (about 30 s). For emblems or anything else, edit `textures/gsrtc_livery.png` in GIMP or Photoshop (`livery_template_guides.png` shows which area is which), then save a 4096² RGBA `.tga` (put `gsrtc_livery_spec.png` in the alpha channel) and re-export. Re-running `make_livery.py` overwrites those `.tga` files.
- **Clean or dusty:** point the body material at `gsrtc_livery.tga` + `gsrtc_livery_nmap.tga`, or `gsrtc_livery_weathered.tga` + `gsrtc_livery_weathered_nmap.tga`. You can also ship both as two cabin "looks". If the 4096² textures are too heavy for your PC, run `make_livery.py --tga-size 2048`.
- **Handling:** the real bus is governed to **80 km/h**; drive with cruise control at 80 to match it. The gearing itself would allow about 118 km/h at 2400 rpm, and this kit does not add a vehicle-specific limiter. After test drives:
  - Too slow on hills at full load? Raise `differential_ratio` (5.0 → 5.3).
  - Revs too high at 80 km/h? Lower it (5.0 → 4.6).
  - Leans too much in corners? Raise `kerb_weight` on the front axle.
- **Later:** opening doors (an animated door locator), a proper right-hand-drive driver's cab with its own interior camera, an Indian air-horn sound (`sounds[]` in `cabin/bus_front.sii`), and LODs (a lower-detail copy without the interior, for when the bus is far away).

## If you publish it

The scripts and the model are yours. GSRTC and Ashok Leyland are real organisations' names and marks. Personal use is fine. If you put it on the Steam Workshop, leave out their official logos and follow the Workshop's rules on trademarks.

---
*Engine, dimensions, tyres, tanks and GVW follow the published Ashok Leyland Viking figures (see "Real-world data"). Gear ratios and kerb weight are estimates. `pull_vanilla.py` and `build_scs.py` were tested on a mock game folder, not on real 1.62 files. Expect a few `game.log` errors on the first run and fix them from the log.*
