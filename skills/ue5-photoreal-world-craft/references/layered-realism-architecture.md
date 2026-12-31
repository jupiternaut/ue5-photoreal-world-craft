# Layered Realism Architecture (Anti-Fake 3D Standard)

This reference defines how to build real-world cities and streets in UE5 + Blender
that survive **both** wide photographic framing **and** close-up, free-roaming
player inspection ("可远观，亦可近玩").

---

## 1. The Four-Tier Physical Distance Budget

Never collapse multiple depth planes onto a single flat texture or low-detail
proxy. Divide every real-world environment into four explicit spatial tiers:

| Tier | Distance | Required Geometry & Material Standard | UE5 Features | Strictly Forbidden |
| :--- | :--- | :--- | :--- | :--- |
| **Tier 1: Touch & Close Craft** | `0–15 m` | True beveled micro-geometry (door frames, bolts, curb wear, recessed steps); **real 3D interior depth behind transparent glass** (3D shelves, products, furniture, vehicle cabins); scanned 2K/4K PBR (Diffuse/Normal/Roughness/AO); vertex-painted dry/wet/puddle/moss zones; authentic street clutter (cables, pipes, AC cages, trash, foliage roots) | Nanite, Lumen, Virtual Shadow Maps, Vertex Paint + MPC weather, Real translucent glass, Physical Material footsteps, Spatial audio occlusion | Flat photo-card hero props (e.g., flat texture vending machine or flat shop door), un-beveled solid boxes, single-image 3DGS, opaque car windows |
| **Tier 2: Midground Landmarks** | `15–350 m` | True 3D bridges (steel trusses, piers, abutments, lighting wash), dynamic water surface, moving 3D boats/vehicles/trains with real interior sightlines, modular multi-material hero buildings (balconies, security cages, AC units, awnings) | Nanite, `Single Layer Water`, Sequencer / MassEntity traffic, Lumen reflections, Level Instances | 2D curved photo cycloramas pretending to be bridges, cruise ships, rivers, or midground landmarks |
| **Tier 3: City Massing** | `350–1500 m` | **Real GIS / OpenStreetMap building footprints + DEM terrain elevation** extruded or assembled via **UE5 PCG Shape Grammar** at **true metric floor heights (`2.8–3.2 m/floor`)**; modular regional facades; `Interior Mapping` parallax windows (effective up to `~150–300 m`); emissive facade & media-wall masks with large unlit dark areas | World Partition, HLOD1, PCG Shape Grammar, ISM/HISM + Per-Instance Custom Data, Lumen Far Field | Stretching a 12-floor mesh to 175 m (`14.4 m/floor` toy look); scattering untextured dark boxes; repeating one hero landmark 10 times |
| **Tier 4: Far Horizon & Sky** | `1500 m+` | Distant mountain ridges, city light-pollution dome, subtle atmospheric aerial perspective, soft sky/water horizon blend | `ExponentialHeightFog`, `VolumetricFog`, `SkyAtmosphere` | Sharp bright horizon seams cutting across water; placing close buildings (`< 400 m`) onto the sky dome |

> **Window Parallax Distance Math**: At `73° HFOV` and `1440p`, a `1.5 m` wide
> window spans `~86 px` at `30 m`, `~26 px` at `100 m`, `~9 px` at `300 m`, and
> `~3 px` at `800 m`. Put real 3D interiors in `0–30 m`, `Interior Mapping`
> parallax shaders in `30–200 m`, and crisp silhouette + emissive window/outline
> masks + aerial perspective beyond `200 m`.

---

## 2. True Tool Boundaries: What Each Technology Should (and Must Not) Build

Do not force one generator to build an entire city. Match each tool to its true
strength:

| Tool / Pipeline | Best Used For | Must NOT Be Used For |
| :--- | :--- | :--- |
| **Blender Precision / Geometry Nodes Modular Kit** | Hero architecture, staircases, bridges, balconies, shopfronts, steel trusses, window frames, street railings — anything requiring straight lines, exact floor alignment, beveled thickness, and separable materials | Organic jagged boulders or cluttered natural foliage from scratch |
| **UE5 PCG Shape Grammar + GIS/OSM + DEM** | Large-scale urban city blocks with real geographic footprints, stepped hillside terraces, varied modular combinations, vegetation scattering | Replacing handcrafted `0–15 m` hero focal storytelling scenes |
| **Photogrammetry / Scanned PBR (PolyHaven, Megascans, RealityScan)** | Wet stone pavers, weathered brick, damp concrete plaster, mossy sandstone cliffs, rusted iron, tree bark/roots, worn asphalt | Clean untextured procedural color fills |
| **Multi-View Video 3DGS (`COLMAP` / `Postshot` + Collision Proxy)** | True 1:1 photorealistic real-world exteriors **when continuous multi-angle 4K walk-through or drone video is available** | Reconstructing walkable hero environments from a **single** photo |
| **Single-Image 3DGS (e.g., Apple SHARP)** | Very subtle view-synthesis near the original camera or ultra-distant reference backdrop | Walkable streets, side-angle viewing, or primary city architecture (melts/breaks off-axis) |
| **AI 3D Meshes (e.g., TRELLIS.2, Hunyuan3D)** | Irregular organic props, rocks, statues, potted plants, street clutter, ornate roof carvings | Whole multi-story buildings (real inspection shows `~250k` tris on a **single material / single 2K UV** = `~16 texels/m` on a 40 m building vs `58 screen px/m` at 30 m, plus zero separable glass/emissive control) |
| **AI Image Generation (2D)** | Concept art, orthographic regional signage, menu boards, clean reference textures — **always paired with separate emissive/roughness masks and real 3D housing/glass** | Replacing 3D midground skylines or pretending a flat texture is a 3D machine/building |

---

## 3. Turning "Flat Sticker" Close-Ups into True 3D Craft

When auditing any `0–15 m` hero prop or scene, apply the **0.5 m Walk-Up Test**:

- **Vending Machine / Display Case**: Never put one flat emissive quad on a box.
  Model the outer chamfered painted-steel cabinet, recessed dark pickup chute,
  recessed **translucent reflective glass door**, internal backlit LED strip,
  6 physical 3D shelves, and instanced 3D bottles/cans inside so parallax shifts
  naturally as the player moves left and right.
- **Vehicles (Hero `0–30 m`)**: Target `80k–200k+` triangles with **separable
  translucent glass** (never `OPAQUE`), modeled interior seats/dashboard/steering
  wheel, recessed wheel arches, clear-coat paint roughness variation, contact
  shadows under tires, and regional license plates. Reserve low-poly proxies for
  distant traffic (`> 100 m`).
- **Wet Night Streets & Rain**: Divide surfaces physically using vertex painting
  and a shared weather Material Parameter Collection (`MPC`):
  - Under eaves / awnings: dry matte (`roughness ~0.80–0.92`, dry footstep SFX);
  - Open steps / curbs: damp worn sheen with dark crevice AO and moss;
  - Low depressions: mirror-like puddles (`roughness ~0.04–0.12`) with raindrop
    ripples that decay smoothly when rain stops while puddles persist.
- **Lumen Modularity Rule**: Per Epic's Lumen technical guidelines, separate
  walls, floors, ceilings, and large furniture into distinct structural shells
  rather than merging an entire room + clutter into one giant monolithic mesh
  (prevents Lumen Surface Cache card coverage failures and light leaks).

---

## 4. Reference Benchmarks Worth Studying

| Reference Work | Core Lesson to Apply |
| :--- | :--- |
| **Etchu-Daimon Station (UE5)** | `fSpy` camera perspective calibration from real photos -> modular blocks -> high-to-low normal baking on stairs & steel bolted joints -> real handheld camera motion |
| **Hong Kong 1993 (UE5)** | Strict `2 m` grid / `3 m` floor height modular library, empty vs. populated prop variants, and **same-camera 3-lighting QA (Day / Dusk / Rainy Night)** |
| **Hitman 3 — Chongqing (IOI)** | Layered dark ambient night + localized color pools, per-droplet time-offset surface wetness shaders, indoor/outdoor audio occlusion, automated nightly fixed-camera regression |
| **MAYBULL Rain Alley (UE5)** | Independent parameters for rain intensity, ripple size/speed, and vertex-painted surface wetness distribution |
| **Afterlight (OpenAI Astra)** | Multi-bounce indirect lighting visibility in dark shadows (preventing crushed black walls with zero material readability) + turning every visual bug into a regression test |
| **PlayCanvas Gaussian Splats FPS / CounterSplat** | Turning true multi-view 3DGS into playable games requires voxel/mesh collision proxies, navmeshes, octree streaming LODs, and light probes |
