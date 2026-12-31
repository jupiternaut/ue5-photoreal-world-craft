---
name: hd2d-realistic-pipeline
description: >-
  Production pipeline and automated QA toolkit for photorealistic oblique-camera
  fantasy RPGs and HD-2D games (Godot 4 Forward+, Blender 5+, optional UE5
  control). Use when building or auditing HD-2D / hybrid 3D-to-2D environments,
  sourcing real CC0 4K HDRIs, matched-source PBR with displacement/POM, scanned
  foliage, sculpted modular architecture, Dead Cells multi-channel normal
  sprites, continuous SHADOWS_ONLY cutaway interiors, or A/B/C rendering
  benchmarks. Strictly forbids silent procedural-box or PIL-drawn art fallbacks.
---

# Oblique / HD-2D Photorealistic Game Art & Rendering Pipeline

## Overview

Codifies the complete asset-sourcing, rendering, cutaway-continuity, character-
pipeline, and automated QA workflow for photorealistic oblique-camera / HD-2D
fantasy games — synthesizing proven techniques from *Etchu Daimon Station*,
*Bodycam*, *Diablo IV*, *Octopath Traveler II*, *Dead Cells*, *Pillars of
Eternity*, *The Ascent*, and *Whisperwood Travelers*.

Its core rule: **photorealism starts with authentic calibrated assets and real
HDRI lighting, never with shader switches piled onto primitive box meshes.**

## Dependencies

- **`spec-strict-delivery`**: Enforce Gate 0 (Spec-Coverage Matrix) and Gate 2–3
  visual/metric sign-off on every milestone.
- **`uv`**: Required to run `scripts/hd2d_pipeline_cli.py` cleanly via `uv run`
  with PEP 723 inline dependencies.
- **`image-generator` subagent (Nano Banana 3)**: For hand-crafted HD-2D pixel
  sprites, portraits, and white-studio concept sheets feeding local 3D generation.
- **Local 3D Foundry (optional, e.g., TRELLIS.2) & Blender 5+**: For high-detail
  40K-tri hero landmarks, high-to-low sculpt normal baking, and multi-channel
  character baking.

## Hard Art & Engineering Red-Lines

Violating any item below is a **blocking build failure** unless the user
explicitly requests a `[GRAYBOX]` lighting-only pass:

1. **No Python Primitive Hero Geometry**: Never build final hero buildings,
   bridges, citadels, or characters from raw `add_box`/`add_cylinder` script
   primitives. Use **PolyHaven scanned models**, **Blender high-to-low sculpted
   meshes with baked normals & Trim Sheets**, or **40K-tri 2K-PBR TRELLIS.2
   hero assets**. Reserve raw primitives strictly for invisible colliders or
   `SHADOWS_ONLY` cutaway roof proxies.
2. **No PIL-Drawn Foliage or Textures**: Never draw leaves, shrubs, cracks, or
   props with `PIL.ImageDraw` polygons. Fetch real CC0 scanned vegetation and
   textures via `hd2d_pipeline_cli.py fetch-polyhaven`.
3. **No `ProceduralSkyMaterial` for Photorealistic Targets**: Always use a real
   CC0 4K `.exr`/`.hdr` HDRI via `PanoramaSkyMaterial`. If download fails, fail
   loudly and ask the user — do not silently substitute a procedural gradient.
4. **Same-Source Matched PBR Only**: Albedo, Normal, Roughness, AO, and
   Displacement must originate from the same physical scan set. Enable POM only
   on deep-relief stone/cobble/gravel surfaces where parallax is visibly
   readable (never on smooth indoor wood planks or plaster).
5. **Proper GI & Cutaway Shadow Continuity**:
   - Fixed-time vertical slices: save static architecture as `.tscn` with
     non-overlapping UV2 and bake `LightmapGI` (or `VoxelGI`); do not default
     to runtime `SDFGI` for tight indoor spaces.
   - Always separate the visible cutaway roof/wall shell from an invisible
     `SHADOW_CASTING_SETTING_SHADOWS_ONLY` shadow proxy so indoor shadows and
     exposure never pop when the roof dissolves.
6. **Mandatory Pre-Assembly Audit**: Run `audit-assets` and `audit-sprites`
   before recording benchmarks or claiming visual completion.

Read [art_redlines_and_lessons.md](./references/art_redlines_and_lessons.md) for
the full catalog of pitfalls (including the Blender `WORLD→CAMERA` normal Z-sign
trap, wet-leaf white bloom glare, and foreground tree camera sightline rules)
and [godot4_pbr_gi_recipes.md](./references/godot4_pbr_gi_recipes.md) for exact
Godot 4.7+ implementations.

## Quick Start

```powershell
# 1. Search and download a real CC0 overcast 4K HDRI from PolyHaven (1 req/s rate-limited)
uv run scripts/hd2d_pipeline_cli.py fetch-polyhaven --type hdris --query "overcast" --resolution 4k --limit 3 --download-dir ./assets/hdri --output ./captures/hdri_fetch.json

# 2. Audit project GLBs, PBR resolutions, HDRI presence, and sky/GI hygiene
uv run scripts/hd2d_pipeline_cli.py audit-assets --project-dir . --output ./captures/asset_audit.json

# 3. Audit pixel sprite sheets or Dead Cells Albedo/Normal/ORM atlases
uv run scripts/hd2d_pipeline_cli.py audit-sprites --sprites-dir ./assets/sprites --output ./captures/sprite_audit.json

# 4. Audit uncapped A/B/C GPU benchmark metrics & cutaway indoor luminance continuity
uv run scripts/hd2d_pipeline_cli.py audit-benchmark --metrics-900p ./captures/benchmark_metrics_900p.json --roof-closed ./captures/cutaway_test_C_closed.png --roof-open ./captures/cutaway_test_C_open.png --output ./captures/benchmark_audit.json
```

## Utility Scripts

All programmatic fetching and verification is handled by
[hd2d_pipeline_cli.py](./scripts/hd2d_pipeline_cli.py). Every subcommand writes
structured JSON to `--output` and exits with code `1` on network failures or
blocking red-line violations (when `--strict` is set).

### `fetch-polyhaven`
Queries PolyHaven's public CC0 REST API (`https://api.polyhaven.com`) and
downloads real HDRIs (`.hdr`/`.exr`), matched-source PBR textures (diffuse,
OpenGL normal, roughness/ARM, displacement), or scanned 3D `.gltf` models.
- Required arguments: `--type {hdris,textures,models}`, `--query`, `--limit`,
  `--output`.
- Optional: `--resolution {1k,2k,4k}` (default `2k`), `--download-dir` (omit to
  run a dry-run search listing matches without downloading), `--asset-id` (fetch
  an exact PolyHaven slug directly).

### `audit-assets`
Inspects a Godot/Blender project directory:
- Parses real `.glb`/`.gltf` triangle counts and UV2 (`TEXCOORD_1`) presence;
- Measures real PBR texture pixel dimensions and flags mismatched resolutions or
  low-res `<1024px` hero textures;
- Verifies at least one real `.hdr`/`.exr` HDRI exists and scans `.gd`/`.tscn`
  files for `ProceduralSkyMaterial` fallback or raw `add_box`/`add_cylinder`
  hero builders;
- Flags violations clearly under `violations[]` and `warnings[]`.

### `audit-sprites`
Inspects transparent sprite sheets and Dead Cells multi-channel atlases:
- Detects residual magenta chroma-key pixels (`#FF00FF` fringe);
- Checks edge-touching opaque pixels (detecting clipped staffs, swords, or
  shoulders caused by naive uniform grid slicing);
- Checks `*_normal*.png` blue-channel mean to catch Blender `WORLD→CAMERA`
  inverted `-Z` normals before they reach the shader;
- Reports uncompressed RGBA8 MiB vs PNG disk KB.

### `audit-benchmark`
Validates A/B/C performance & cutaway benchmark outputs:
- Detects VSync-clamped fake timings (`16.5–16.8 ms` across differing workloads);
- Checks 24.5° vs 35° camera pitch character screen-height drift (flags >5%
  mismatch);
- Computes indoor roof-closed vs roof-open luminance delta to verify
  `SHADOWS_ONLY` cutaway continuity;
- Flags 60 fps (`16.7 ms`) budget overruns transparently without sugarcoating.

## Workflow

1. **Gate 0 — Real-Scale & Spec Matrix**: Measure reference proportions (step
   rise `0.18 m × 0.34 m`, doorway `1.4 m × 2.35 m`, bridge width `4.2 m`, wagon
   ruts `1.45 m`) and present the `spec-strict-delivery` coverage matrix.
2. **Gate 1 — Real CC0 Asset & HDRI Acquisition**: Run `fetch-polyhaven` for
   4K overcast/dusk HDRI, matched PBR + displacement sets, and scanned trees/
   rocks. Generate unique hero landmarks via Nano Banana 3 → TRELLIS.2 or
   Blender high-to-low sculpt baking. Run `audit-assets`.
3. **Gate 2 — Character Pipeline & Channel QC**:
   - **Real-time 3D Hero (Route C, recommended for customizable hero/Boss)**:
     High-detail rigged GLB with differential rain wetness/drying shader.
   - **Pre-rendered Normal Sprites (Route B, best for fixed-outfit crowds/mobs)**:
     Bake Albedo + Camera-Space Normal + ORM, then run `audit-sprites` and
     visually inspect a 3-row channel QC strip before engine integration.
4. **Gate 3 — Lighting, Cutaway Continuity & A/B/C Benchmark**:
   - Bake `LightmapGI` on static `.tscn` architecture + place local
     `ReflectionProbe`s + verify `SHADOWS_ONLY` cutaway continuity.
   - Run uncapped (`VSYNC_DISABLED`) 900p & 1440p A/B/C tests across the
     4-act choreography, inspect every rendered PNG, then run `audit-benchmark`.

## Rate Limiting

`hd2d_pipeline_cli.py` enforces a **cross-process file-lock rate limit of 1.0
request/second** against `api.polyhaven.com` and `dl.polyhaven.org` (using
`time.monotonic()` + temp lock file), sends a descriptive PolyHaven-compliant
`User-Agent` header, retries `429`/`5xx` with exponential backoff, raises a
dedicated `RateLimitError` on persistent `429`, and surfaces full HTTP error
bodies on `4xx`.

## Common Mistakes

1. **Ignoring Blender's inverted `-Z` in `WORLD→CAMERA` normal bakes**: Leaves
   baked Dead Cells sprites looking green/red instead of lavender-blue and breaks
   front directional lighting. Always run `audit-sprites` and negate Z in the
   Godot view-space shader.
2. **Enabling POM or vertex moss on smooth indoor oak/plaster**: Causes indoor
   wooden floorboards to blur flat or turn olive-green. Gate both moss and rain
   strictly by `exposed = 1.0 - roof_shelter`, and set `pom_depth = 0.0` on
   smooth wood/plaster.
3. **Placing foreground parallax trees inside the south-to-north camera cone**:
   A single tree placed directly south of a bridge or forge completely blocks
   the hero at 24.5° pitch. Check every Act camera sightline on single stills
   before recording video.
