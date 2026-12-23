# Escape Protocol — The Boot Sector

Procedural, metre-scale Blender environment for the first Escape Protocol region.

## Requirements

- Blender 4.x or newer
- No external Python packages or downloaded assets

## Important: build in stages

Do **not** run the old one-shot workflow. The generator now creates one part at a time and saves after every stage. This keeps Blender responsive and lets you stop between districts.

From the repository root, run the base structure first:

```bash
blender --background --python blender/the_boot_sector.py -- --stage base
```

Then append each district to the saved `The_Boot_Sector.blend` file, one Blender process at a time:

```bash
blender --background The_Boot_Sector.blend --python blender/the_boot_sector.py -- --stage awakening
blender --background The_Boot_Sector.blend --python blender/the_boot_sector.py -- --stage power
blender --background The_Boot_Sector.blend --python blender/the_boot_sector.py -- --stage plant
blender --background The_Boot_Sector.blend --python blender/the_boot_sector.py -- --stage security
blender --background The_Boot_Sector.blend --python blender/the_boot_sector.py -- --stage control
```

Optional stages should be run only after the main districts:

```bash
blender --background The_Boot_Sector.blend --python blender/the_boot_sector.py -- --stage transit
blender --background The_Boot_Sector.blend --python blender/the_boot_sector.py -- --stage details
blender --background The_Boot_Sector.blend --python blender/the_boot_sector.py -- --stage lighting
blender --background The_Boot_Sector.blend --python blender/the_boot_sector.py -- --stage camera
```

Each command opens the existing blend file, adds only the requested part, and saves it again. Close Blender between commands if running interactively. If a stage is too heavy, skip `details` or run it later. The `base` stage creates the cavern shell and district floors; the five district stages add their own architecture.

## Stage names

| Stage | Adds |
|---|---|
| `base` | Cavern shell, structural roof, utility trunks and district floors |
| `awakening` | Awakening Chamber |
| `power` | Power Distribution |
| `plant` | Initialization Plant |
| `security` | Boot Security |
| `control` | Boot Control |
| `transit` | Connecting corridors and exposed utility bridges |
| `details` | Small props, cable bundles, ladders, warning details |
| `lighting` | Industrial lighting and atmospheric haze |
| `camera` | Hero and interior cameras plus compositor setup |

The script uses EEVEE preview settings (1600×900 at 60%) to avoid starting with an expensive Cycles render. You can switch to Cycles and raise resolution/samples after the scene is assembled.

## Districts

1. Awakening Chamber — empty containment pods, emergence dais and observation gallery.
2. Power Distribution — transformer bays, switchgear, busbars, cable trenches and high-voltage gantries.
3. Initialization Plant — three assembly lines, robotic gantries, unfinished entity capsules and bridge crane.
4. Boot Security — biometric scanner, fortified control room, guard towers, fencing and bollards.
5. Boot Control — concentric command platform, central boot core, radial bridges and command consoles.

The generator builds procedural geometry and materials. It is a substantial blockout/architectural foundation, not a finished AAA asset; authored hero props, scanned PBR materials and decals can be added later.
