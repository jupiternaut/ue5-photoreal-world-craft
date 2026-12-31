---
name: ue5-photoreal-world-craft
description: >-
  End-to-end production protocol and quality gate for building photorealistic,
  close-range walkable real-world cities, streets, and architectural environments
  in Unreal Engine 5 (5.4-5.9+) and Blender. Use when creating, restoring,
  upgrading, or auditing realistic UE5/Blender environments from real-world
  photos, video, or GIS/OSM data to prevent 2D-wallpaper parallax breaks,
  stretched toy buildings, coordinate/mirroring bugs, engine build deadlocks,
  and biased self-QA.
---

# UE5 + Blender Photorealistic World Craft

## Overview

This skill codifies a strict, battle-tested production and verification workflow
for real-world photorealistic environments in **Unreal Engine 5** and **Blender**.
It solves the most common failure modes of AI-assisted 3D environment building:
- **"Pretty from one angle, broken up close"** (2D photo cycloramas masquerading as
  midground 3D, flat photo stickers on close-up props, zero lateral parallax).
- **Toy-scale distortion** (stretching modular buildings vertically into 10m+ floors,
  misusing single-image 3DGS or single-material AI meshes for hero architecture).
- **UE5 + Blender pipeline traps** (glTF Y-axis mirroring & backwards signage,
  `u.Rotator(roll, pitch, yaw)` positional-arg bugs, UBT UBA deadlocks, MPC GC
  crashes, Lumen surface cache overflow, Nanite/ISM material fallback warnings).
- **Biased self-grading** (the builder agent declaring its own output "AAA /
  photorealistic" without independent audit from a packaged standalone `.exe`).

Read the companion manuals under `references/` whenever you enter their stage:
- [Layered Realism Architecture](./references/layered-realism-architecture.md)
- [UE5 & Blender Technical Pitfalls](./references/ue5-blender-pitfalls.md)
- [Independent QA & Anti-Fake Rubric](./references/independent-qa-rubric.md)

## Dependencies

- **No external third-party skills required** (self-contained instruction and
  reference protocol).
- **Recommended runtime tools**: Unreal Engine 5.4–5.9+, Blender 4.x/5.x,
  real photogrammetry PBR libraries (PolyHaven / Quixel Megascans), GIS/OSM data
  for city massing, and an independent read-only subagent for final QA.

## Quick Start

When starting any realistic UE5/Blender scene or city build:
1. Lock **reference photos / real dimensions / camera lens & sightline math** first.
2. Assign every asset to its strict **4-tier 3D distance layer** (never place a 2D
   photo card inside the `0–350 m` interactive/midground zone).
3. Restore and verify **one isolated hero scene at a time** — inspect under
   **daylight first** for geometry/scale, then **night/weather** for mood.
4. Apply every UE5 + Blender technical safeguard (coordinate handedness, named
   `Rotator` args, `-NoUBALocal`, `UPROPERTY` MPC retention, `AlwaysSpawn`,
   Nanite/ISM flags, `Lumen AtlasSize`).
5. Package a **standalone Win64 `.exe`** (never `.cmd` launcher scripts) and hand
   all captures, lateral-walk frames, and logs to an **independent read-only QA
   auditor** before combining scenes or declaring completion.

## Workflow

### 1. Real-World Calibration & Scope Lock (Before Any Modeling)
- Collect real-world reference photos (4K stills or video frames) and determine
  real metric dimensions (stair riser `16–18 cm`, standard floor height `2.8–3.2 m`,
  railing `1.0–1.1 m`, vehicle length `4.4–4.8 m`, transit car `13.6–19 m`).
- Perform **camera vanishing-line & sightline math** (`fSpy` or trigonometric
  focal-length / elevation / clearance calculation) before placing hero focal
  elements (e.g., verifying through-window visibility for elevated rail/bridges).
- **Single-Scene-First Rule**: Never build or expand a massive city map before
  restoring and visually approving isolated hero scenes. Isolate scenes cleanly
  (or use **Level Instances**) so craft is preserved when later combined.
- **Error Handling**: If real dimensions or multi-view references are missing,
  explicitly disclose assumptions to the user and lock metric bounds before
  generating geometry — never eyeball arbitrary scales.

### 2. Distance-Layered True-3D Architecture Planning
Read [layered-realism-architecture.md](./references/layered-realism-architecture.md)
and assign every visual element to its physical layer:
- **Layer 1 (`0–15 m` — Touch & Close-Inspection Hero)**:
  - Must withstand `0.5 m` inspection and `A/D` lateral strafing.
  - Real beveled geometry, recessed doors/windows, **true interior depth behind
    transparent glass** (e.g., 3D shelves & 3D bottles inside vending machines,
    walkable shop interiors, real vehicle cabins/seats/dashboards).
  - Real scanned PBR (diffuse + normal + roughness + AO) + **vertex-painted
    dry/wet/puddle/moss zones** (sheltered eaves dry, low recesses pooled).
  - Never use a single flat photo-card quad as a close-up hero prop facade.
- **Layer 2 (`15–350 m` — Midground Landmarks & Active World)**:
  - Bridges, riverbanks, dynamic water (`Single Layer Water`), moving ships,
    rail/traffic, and signature landmarks MUST be **true 3D meshes** with real
    Lumen lighting, shadows, and reflections.
  - **Hard Prohibition**: Never collapse bridges, boats, or midground landmarks
    onto a curved 2D background cyclorama.
- **Layer 3 (`350–1500 m` — True-Coordinate 3D City Massing)**:
  - Use **real GIS/OpenStreetMap building footprints + DEM elevation + UE5 PCG
    Shape Grammar** with real floor-by-floor modular assembly (`2.8–3.2 m/floor`),
    `Interior Mapping` parallax windows, and emissive facade masks.
  - **Hard Prohibition**: Never vertically stretch a fixed-story building mesh to
    fake skyscraper height, and never scatter untextured dark Python boxes.
- **Layer 4 (`1500 m+` — Horizon & Atmospheric Depth)**:
  - Distant mountain silhouettes, `ExponentialHeightFog` + `VolumetricFog`, and
    subtle sky glow — cleanly blended so no bright seam cuts the water horizon.
- **AI 3D & 3DGS Boundary Rules**:
  - **Single-image 3DGS (e.g., Apple SHARP)**: Reference/distant backdrop only;
    never use as walkable close/midground architecture.
  - **Multi-view video 3DGS**: Valid for photorealistic real-world exteriors
    **only** when continuous multi-angle 4K video exists + paired with collision
    proxy meshes.
  - **AI 3D Generators (e.g., TRELLIS.2 / Hunyuan3D)**: Inspect actual exported
    triangle count, material slot count, and texel density (`texels/m`) before
    use. Restrict to organic clutter, rocks, foliage, statues, and irregular
    street props — never whole-building modular shells requiring crisp floors,
    separable emissive windows, and close-up UV density.
- **Error Handling**: If multi-view video or paid assets are unavailable, fall
  back transparently to **Blender precision modular kits + CC0 photogrammetry PBR
  + GIS/OSM PCG massing**; never silently substitute a 2D photo wall as 3D.

### 3. Precision Modeling & Asset Authoring in Blender
Read [ue5-blender-pitfalls.md](./references/ue5-blender-pitfalls.md) before exporting:
- Keep architectural walls, floors, ceilings, windows, and interiors as
  **separate meshes / separate material slots** (required for accurate UE5 Lumen
  surface cards, separable glass/emissive/wetness control, and rain/day-night
  toggling).
- Apply **UE Left-Handed Coordinate Conversion** cleanly before glTF export when
  authoring in UE coordinates (`+X` forward, `-Y` left, `+Y` right, `+Z` up):
  negate vertex `Y` and flip face winding so UE Interchange's `Y`-negation lands
  on exact left/right placement AND left-to-right readable signage (zero mirrored
  text, zero backface culling).
- Strip hidden rig/helper meshes (e.g., glTF bone visualizer `Icosphere` objects
  or `glTF_not_exported` collections) before export.
- Never scale exported meshes negatively (`-1`) inside UE (breaks Nanite and
  normals).

### 4. UE5 Scene Assembly, Lighting & Engineering Hygiene
Read [ue5-blender-pitfalls.md](./references/ue5-blender-pitfalls.md) during setup:
- **Always use named parameters** in Unreal Python `u.Rotator(roll=..., pitch=..., yaw=...)`.
- **Material & Rendering Zero-Warning Setup**:
  - Enable `used_with_nanite=True` on all opaque Nanite materials and
    `used_with_instanced_static_meshes=True` on all instanced/PCG/foliage materials.
  - Set `r.LumenScene.SurfaceCache.AtlasSize=4096` (or appropriate budget) so no
    red `Lumen surface cache atlas oversubscribed` warning appears on screen.
  - Place `[DevOptions.Shaders]` (`NumUnusedShaderCompilingThreads=2`) at the
    **very end** of `DefaultEngine.ini` so it never hijacks `[SystemSettings]` CVars.
- **C++ / Runtime Stability**:
  - Always hold `UMaterialParameterCollection` assets in a `UPROPERTY()` alongside
    their `UMaterialParameterCollectionInstance` so GC never crashes on maps that
    do not directly reference the MPC (`Assertion failed: Collection.IsValid()`).
  - Set `SpawnCollisionHandlingMethod = ESpawnActorCollisionHandlingMethod::AlwaysSpawn`
    on player pawns to prevent spawn failures on dense stairs/terrain.
  - Avoid UE 5.9 UBA local executor `cl.exe` deadlocks by passing `-NoUBALocal`
    to `Build.bat`.
- **Lighting Discipline**:
  - Verify geometry, bevels, proportions, and PBR roughness in **neutral overcast
    daylight first** (`Day` check) before switching to night/rain grading.
  - For night scenes, preserve deep natural dark shadows with localized practical
    light pools (streetlamps, shopfronts, interior windows) rather than cranking
    global `SkyLight` or unshadowed fill spotlights.

### 5. Fast Verification Loop & Standalone Packaging
- Implement a **single-process multi-camera batch capture mode** (e.g.,
  `-BatchDir=<dir>`) to capture all cameras in ONE engine launch (~20s) instead
  of cold-booting UE per shot.
- Capture **both**:
  1. Fixed reference-matched viewpoints (for 1:1 side-by-side comparison sheets);
  2. **Lateral walk / close-up / off-axis frames** (`A/D` strafe & `0.5–1.5 m`
     inspection) specifically designed to expose 2D cards, flat props, floating
     geometry, or seams.
- **Packaging Rule**: Deliver a **packaged standalone Win64 `.exe`** (with
  `nvngx_dlss.dll` copied alongside the binary when DLSS is enabled). Never
  deliver `.cmd` / `.bat` launcher scripts as the final user deliverable.
- Run the final verification batch **directly from the packaged `.exe`**, not
  only from Editor PIE.

### 6. Independent Read-Only QA Audit (Mandatory Gate)
Read [independent-qa-rubric.md](./references/independent-qa-rubric.md) and delegate
verification to a **separate read-only QA auditor** (never self-grade):
- Confirm packaged `.exe` + DLL existence, `ExitCode=0`, and clean GPU metrics.
- Confirm `0` Nanite missing-usage warnings, `0` ISM missing-usage warnings, `0`
  Lumen oversubscribed warnings, and `0` runtime errors/ensures in the packaged
  `.exe` log.
- Confirm SHA-256 hashes of all protected legacy/baseline maps remain 100% intact.
- Visually inspect every 1:1 comparison sheet AND off-axis/close-up shot, listing
  **every remaining visual flaw honestly** (never exaggerate or hide seams,
  overexposure, color mismatches, or 2D card artifacts).
- **Error Handling**: If ANY technical gate fails (non-zero warnings, crash, hash
  drift, broken spawn) or ANY scene fails visual fidelity, fix the root cause and
  re-audit before presenting as approved.

### 7. User Review Before World Stitching
- Present the packaged standalone `.exe`, 1:1 comparison sheets, exact measured
  numbers, and the independent QA auditor's honest flaw list to the user.
- Wait for explicit user approval of individual scene fidelity before stitching
  scenes into a larger continuous street/city map.

## Common Mistakes

1. **Mistaking a single-angle photo match for a real 3D game world**: Wrapping a
   4K photo onto a curved backdrop passes a static screenshot check but collapses
   the instant the player walks closer or strafes sideways. Always test lateral
   parallax and close-up (`0.5–1.5 m`) views.
2. **Positional `u.Rotator(0, yaw, 0)` in Unreal Python**: Unreal's Python
   `Rotator` constructor is `(roll, pitch, yaw)`, NOT `(pitch, yaw, roll)`.
   Positional calls silently pitch buildings and skyline plates sideways or
   upside-down. Always pass keyword arguments.
3. **Trusting claimed specs instead of inspecting actual exported files**: Always
   verify real GLB triangle counts, material slots, UV channels, glass blend
   modes (`OPAQUE` vs `TRANSLUCENT`), and runtime packaged `.exe` logs before
   accepting any asset or claiming a fix succeeded.
4. **Hiding modeling flaws under dark night lighting**: Always validate scale,
   bevels, floor heights, and seams under neutral daylight before tuning dark
   night atmosphere.
