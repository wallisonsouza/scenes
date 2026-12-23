# Escape Protocol — The Boot Sector

Procedural, architectural-scale Blender scene generator for the first Escape Protocol environment.

## Requirements

- Blender 4.x or newer
- Cycles enabled (bundled with Blender)
- No Python packages or external assets required

## Generate the scene

From the repository root:

```bash
blender --background --python blender/the_boot_sector.py
```

The script saves `The_Boot_Sector.blend` in Blender's current working directory (the `//` output path).

Open the resulting blend file and render the active **Hero | Boot Sector establishing shot** camera. The script also creates individual interior cameras for each district.

## Districts

1. Awakening Chamber — empty containment pods, emergence dais and observation gallery.
2. Power Distribution — transformer bays, switchgear, busbars, cable trenches and high-voltage gantries.
3. Initialization Plant — three assembly lines, robotic gantries, unfinished entity capsules and bridge crane.
4. Boot Security — biometric scanner, fortified control room, guard towers, fencing and bollards.
5. Boot Control — concentric command platform, central boot core, radial bridges and command consoles.

The environment uses metre-scale dimensions, procedural weathered materials, layered architectural geometry, practical industrial lighting, subtle atmospheric volume and a cinematic overview camera.

## Performance

This is a high-detail environment generator, not a low-poly preview. The default render is 2560x1440 with 48 Cycles samples. For a faster preview, reduce `CFG["render_samples"]`, `CFG["resolution_x"]`, and `CFG["resolution_y"]` near the top of the script. Reduce `CFG["detail_density"]` only after adapting the detail-generation loops; it is reserved for future tuning.

The script creates geometry procedurally and does not download textures or models. For a final AAA-quality production asset, replace selected procedural surfaces and hero props with authored or licensed PBR textures, decals, and high-resolution meshes.
