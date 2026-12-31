# Hard-Won Art Red-Lines & Engineering Lessons

Distilled directly from building and auditing `MogeGameStudio` (V0.2–V0.4),
`MiddleRealm2D`, and `PassgateTown` (A/B/C benchmark) against *Etchu Daimon
Station*, *Bodycam*, *Diablo IV*, *Octopath Traveler II*, *Dead Cells*, *Pillars
of Eternity*, and *Whisperwood Travelers*.

---

## 1. Asset Fidelity Lessons (Why Prototypes Look Like Toys)

| Trap We Hit | Why It Failed Visually | Mandatory Fix |
|---|---|---|
| Building bridge, tavern, citadel & rigged knight from Python `add_box`/`add_cylinder` | Flat chamfered blocks look like Lego even with 4K PBR, SDFGI, and POM layered on top | Source scanned architecture/props via PolyHaven, high-to-low Blender sculpt baking (3-step stair kits, damaged stone edges), or 40K-tri 2K-PBR TRELLIS.2 hero models |
| Drawing tree leaf cards with `PIL.ImageDraw.polygon` | Cartoon flat green polygons immediately break photographic believability | Use real scanned 3D trees (`tree_small_02` etc. from PolyHaven) or real scanned alpha leaf sheets |
| Using `ProceduralSkyMaterial` for realistic scenes | Lacks real cloud/horizon luminance variation; metallic armor and puddles reflect sterile gradients | Always fetch a real CC0 4K `.exr`/`.hdr` HDRI via `fetch-polyhaven` and mount on `PanoramaSkyMaterial` |
| Mixing Albedo from one scan with Normal/Rough from another (`stone_tiles_02` + `aerial_rocks_02`) | Cracks, mortar lines, and specular highlights misalign | Require matched same-source texture packs (`Diffuse + nor_gl + Rough/ARM + Displacement`) |
| Uniform `W / cols` slicing of AI sprite sheets | Outer padding shifts columns so staffs, hammers, and shoulders get cleanly sliced off | Slice using opaque alpha projection spans (`row_spans` & `col_spans` with gap merging) and run `audit-sprites` |

---

## 2. Character Pipeline Lessons (Route A vs B vs C)

Empirical measurements from `PassgateTown` (RTX 5080, 1600×900 & 2560×1440,
exact same 1.82 m knight geometry & 4 animations):

- **Route B (*Dead Cells* 8-dir × 4-action × 8-frame = 256 frames @ 128×160, 3 channels)**:
  - Disk: **11.78 MB** PNG (`4096×1280` × 3 atlases) | Raw RGBA8: **60.0 MiB** for ONE outfit & 4 actions.
  - Adding 10 armor swaps multiplies raw data to **600 MiB**; fixed 45° snaps and flat billboard shadows remain visible during slow camera pans.
  - **Normal Z-Sign Trap**: Blender's `ShaderNodeVectorTransform(WORLD → CAMERA)` writes `-Z` facing the camera (`B < 0.25` on chest). In Godot View Space (`+Z` toward viewer), you **must** negate Z (`vec3(raw_n.x, raw_n.y, max(0.08, -raw_n.z))`) or convert explicitly during bake.
- **Route C (Real-Time Rigged 3D Knight + Stylized-Realistic PBR)**:
  - Disk: **218.9 KB** GLB (54× smaller than Route B!), **0 byte** incremental cost for cloak/heraldry/gear swaps, smooth 360° dynamic firelight specular, true volumetric shadows, and only **+0.34 ms** GPU cost over Route B at 900p (`11.70 ms` vs `11.36 ms`).
- **Recommended Split**:
  - **Route C** for customizable hero, mounts, major NPCs, and large bosses.
  - **Route B** for distant fixed-outfit villagers and repetitive mob packs.
  - **Pillars of Eternity 4-Layer Background (`Final + Depth + Normal + Albedo`)**: Best for fixed-camera distant citadels and extreme-detail non-traversable interiors; never substitute a 900-tri primitive cylinder castle for a hero distant vista.

---

## 3. Lighting, Cutaway & Camera Stability Lessons

1. **Cutaway Roof Shadow Continuity (`SHADOWS_ONLY` Proxy)**:
   - Never simply hide/fade the exterior roof mesh when entering a building — doing so disables shadow casting and floods the interior with sunlight (`luma 0.43 → 0.53` pop).
   - Export an enclosed `*_shadow_proxy.glb` mounted on a separate node with `SHADOW_CASTING_SETTING_SHADOWS_ONLY` that stays active while the visible shell dissolves.
2. **GI Selection Rule**:
   - Fixed-time vertical slice → save static architecture as `.tscn` with non-overlapping UV2 and bake **`LightmapGI`** (cleanest interior bounce, lowest 1440p GPU cost).
   - Dynamic local rooms → **`VoxelGI`**.
   - Full open day/night → **`SDFGI`**, noting its ~5 ms overhead at native 1440p (`19.2 ms` vs `13.8 ms` baseline on RTX 5080 with 4 cascades + SSR + MSAA 4×) and light-leaking quirks on thin walls.
3. **Roof-Coverage Rain Mask & Indoor Hygiene**:
   - Compute `exposed = 1.0 - roof_shelter(world_pos)` **before** applying moss, wet darkening, or puddle ripples so indoor dry oak floors never turn mossy or ripple.
   - Stamp wet boot `Decal` footprints indoors only while `boot_wetness > 0.1`, and dry steel/leather/wool cloth at distinct physical rates (`0.34 / 0.16 / 0.08` per sec).
4. **Wet Leaf White-Hotspot Prevention**:
   - Keep foliage `ROUGHNESS >= 0.44` and `SPECULAR <= 0.32` even in rain; lower roughness causes flat leaf quads to mirror the sun/sky into blinding white bloom patches.
5. **Reverse-Z Silhouette & DoF Rules**:
   - Enable `occluded_silhouette.gdshader` **ONLY on the playable hero** (never on indoor stationary NPCs, or they glow X-ray through closed walls). Use `0.0022` reverse-Z depth bias to prevent self-occlusion halos.
   - Never hardcode fixed `dof_blur_near_distance`; track live view-space depth of the hero every frame (`depth ± focus_margin`).
   - When comparing 24.5° vs 35.0° camera pitches, adjust distance by `cos(pitch_b) / cos(pitch_a)` (`17.5 m → 15.75 m`) so hero pixel height stays strictly matched (`158 px == 158 px`).
6. **Camera Sightline Rule**:
   - At 24.5° pitch looking south-to-north (`+Z → -Z`), any tall tree placed directly south (`+Z`) of a bridge, forge, or boss arena will fill the camera lens. Keep a clear south sight-corridor for every hero landmark.
