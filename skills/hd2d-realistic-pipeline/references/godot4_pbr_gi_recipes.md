# Godot 4.7+ Forward+ Recipes for Photorealistic Oblique / HD-2D

## 1. Real 4K CC0 HDRI Environment (`PanoramaSkyMaterial`)

Never use `ProceduralSkyMaterial` when photographic lighting/reflections are requested:

```gdscript
var sky := Sky.new()
var pmat := PanoramaSkyMaterial.new()
pmat.panorama = load("res://assets/hdri/overcast_soil_puresky_4k.exr") as Texture2D
pmat.energy_multiplier = 0.85
sky.sky_material = pmat
env.sky = sky
env.background_mode = Environment.BG_SKY
env.ambient_light_source = Environment.AMBIENT_SOURCE_SKY
env.reflected_light_source = Environment.REFLECTION_SOURCE_SKY
env.tonemap_mode = Environment.TONE_MAPPER_ACES
```

## 2. Static `.tscn` + `LightmapGI` Baking Checklist

Runtime-instantiated procedural meshes cannot be baked by `LightmapGI`. To follow
the fixed-time GI spec:
1. Export static architecture GLBs with non-overlapping UV2 (`TEXCOORD_1`).
2. Save static architecture + baked lights + `LightmapGI` node inside a dedicated
   scene (`scenes/static_town.tscn`) with `gi_mode = GeometryInstance3D.GI_MODE_STATIC`.
3. Bake lightmaps (`LightmapGI` quality medium/high, bounces `3`, `use_texture_for_bounces = true`,
   `directional = true`) before adding dynamic runtime characters and moving torches.
4. Pair with `ReflectionProbe` nodes (`box_projection = true`, `interior = true` indoors)
   for off-screen specular reflections when bright windows/skies pan outside SSR bounds.

## 3. Continuous `SHADOWS_ONLY` Cutaway Tavern Pattern

```gdscript
# Visible shell dissolves via mesh.transparency (0 -> 1); Shadow proxy NEVER turns off!
for mi: MeshInstance3D in shadow_proxy_root.find_children("*", "MeshInstance3D", true, false):
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY
```

Verify continuity by locking exposure & lights, capturing `roof_closed.png` and
`roof_open.png` on the exact same camera, and running `hd2d_pipeline_cli.py audit-benchmark`.

## 4. POM Safety Clamp (Stone/Cobbles Only)

```glsl
// Set pom_depth = 0.0 on smooth oak planks, plaster, and roof tiles!
if (pom_enabled && pom_depth > 0.001) {
	vec2 delta_uv = clamp(v_view_tan.xy / max(0.45, v_view_tan.z), vec2(-1.2), vec2(1.2)) * pom_depth / 8.0;
	// 8-step raymarch + 1 linear refinement step
}
```

## 5. Uncapped Benchmark Harness & Packaging Hygiene

- **Uncapped Timing**: Always call `DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)`
  at the start of CLI benchmark modes, warm up 15+ frames, then sample 40+ frames
  with `Time.get_ticks_usec()` for true median & P95 ms.
- **GDScript Hygiene**: Never use Python tuple loops `for x in (-1, 1):` (use `[-1, 1]`),
  explicitly type `var k: Key = (event as InputEventKey).keycode`, and run
  `Godot_v4.7.2-stable_win64_console.exe --headless --path . --check-only --script ...`
  on every script after `--import`.
- **`.gdignore` Hygiene**: Place empty `.gdignore` files in `tools/`, `build/`,
  `captures/`, and `assets/concepts/` BEFORE `--import` so scratch files never bloat `.exe`.
- **Local FFmpeg Codec**: If system `ffmpeg` lacks `libx264`, encode MP4 cleanly with
  `-c:v mpeg4 -q:v 3 -c:a aac -b:a 192k -pix_fmt yuv420p`.
