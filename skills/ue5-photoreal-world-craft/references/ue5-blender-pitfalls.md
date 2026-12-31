# UE5 + Blender Battle-Tested Technical Pitfalls & Fixes

Every pitfall below was encountered, diagnosed from engine source/logs, and
verified fixed in real UE 5.9 + Blender 5.2 production runs. Check this list
before writing export scripts, UE Python assembly scripts, C++ runtime code, or
packaging commands.

---

## 1. Blender -> UE5 glTF Handedness Mirroring & Backwards Signage

**Symptom**: Entire scene imports mirrored left-to-right in UE5; signs/banners
read backwards; cameras and lights placed in UE coordinates point at empty space.

**Root Cause**: Blender uses right-handed Z-up; UE5 uses left-handed Z-up (`+X`
forward, `-Y` left, `+Y` right, `+Z` up). UE5's glTF Interchange importer negates
the `Y` axis (`UE_Y = -Blender_Y`) on import.

**Verified Fix**:
- Author all scene coordinates directly in **UE Left-Handed Z-up** inside your
  Blender generator script so coordinates match UE cameras and lights 1:1.
- Immediately before `bpy.ops.export_scene.gltf(...)`, run a handedness pre-flip
  on every exported mesh object:
  ```python
  for obj in exported_objects:
      me = obj.data
      for v in me.vertices:
          v.co.y = -v.co.y
      me.flip_normals()
      me.update()
  ```
- For textured signage quads facing a viewer in UE coords where `p0=BL(0,0)`,
  `p1=BR(1,0)`, `p2=TR(1,1)`, `p3=TL(0,1)`, wind the pre-flip quad as
  `(p1, p0, p3, p2)` with UVs `[(1,0), (0,0), (0,1), (1,1)]`. After `y = -y` +
  `flip_normals()` + UE glTF import, **both** outward normal direction and
  left-to-right text reading are guaranteed exact.
- **Never** fix mirroring by setting `Scale Y = -1` inside UE — negative scale
  corrupts Nanite tangents/normals and breaks physics/VSM.

---

## 2. Unreal Python `u.Rotator` Positional Argument Trap

**Symptom**: Buildings, skyline plates, or props tilt violently sideways (`pitch`)
or spawn upside-down when you intended a horizontal `yaw` rotation.

**Root Cause**: Unreal Python's `unreal.Rotator(roll, pitch, yaw)` constructor
takes **`roll` first, `pitch` second, `yaw` third** — NOT `(pitch, yaw, roll)`.
Writing `u.Rotator(0.0, yaw, 0.0)` silently sets `pitch = yaw`!

**Verified Fix**:
- **Always** use explicit keyword arguments everywhere in Unreal Python:
  ```python
  u.Rotator(roll=0.0, pitch=0.0, yaw=yaw_deg)
  ```

---

## 3. Hidden glTF Bone Visualizers & Unwanted Collections in Blender

**Symptom**: Floating spheres (`Icosphere`) or rig widgets appear inside imported
NPC/vehicle meshes.

**Root Cause**: Imported glTF armatures leave helper bone shapes inside
`glTF_not_exported` collections or hidden meshes that blanket export scripts
accidentally include.

**Verified Fix**: Explicitly filter out `icosphere` meshes and any objects inside
`glTF_not_exported` collections prior to mesh merge or glTF export.

---

## 4. UE 5.9 UBT `UnrealBuildAccelerator` Local `cl.exe` Deadlock

**Symptom**: `Build.bat` prints `Using Unreal Build Accelerator local executor`
and hangs indefinitely with `cl.exe` frozen at `< 1s CPU / ~28 MB RAM`.

**Root Cause**: Intermittent Detours hooking deadlock in UE 5.9's UBA local
executor when compiling multiple `.cpp` actions.

**Verified Fix**:
- Pass **`-NoUBALocal`** to `Build.bat` (`Build.bat Target Win64 Development -Project=... -WaitMutex -FromMsBuild -NoUBALocal`). Incremental compiles drop from
  infinite hangs to ~7–18 seconds on multi-core CPUs.

---

## 5. `DefaultEngine.ini` Section Hijacking & Shader Compilation Cores

**Symptom**: Putting `[DevOptions.Shaders]` in the middle of `[SystemSettings]`
silently moves every subsequent `r.*` rendering CVar out of `[SystemSettings]` so
engine rendering settings stop taking effect!

**Verified Fix**:
- Always place `[DevOptions.Shaders]` at the **very bottom** of
  `Config/DefaultEngine.ini`:
  ```ini
  [DevOptions.Shaders]
  NumUnusedShaderCompilingThreads=2
  ```
  (Uses `N - 2` physical cores for `ShaderCompileWorker` instead of UE's default
  half-core cap.)

---

## 6. `UMaterialParameterCollection` Cross-Map GC Crash

**Symptom**: Packaged or `-game` run crashes ~4 seconds after startup (first GC
cycle) with:
```text
Assertion failed: Collection.IsValid() [ParameterCollection.cpp]
```

**Root Cause**: Holding only `TObjectPtr<UMaterialParameterCollectionInstance>`
in a `UPROPERTY()` does **not** prevent Garbage Collection from destroying the
underlying `UMaterialParameterCollection` asset if the current map has no
material referencing that MPC!

**Verified Fix**:
- Store **both** the asset and the instance as `UPROPERTY()` members:
  ```cpp
  UPROPERTY() TObjectPtr<UMaterialParameterCollection> WeatherMPCAsset;
  UPROPERTY() TObjectPtr<UMaterialParameterCollectionInstance> WeatherParams;
  ```
- Guard every runtime update with `if (IsValid(WeatherMPCAsset) && IsValid(WeatherParams))`.

---

## 7. Player Pawn Failing to Spawn on Tight Stairs / Uneven Floors

**Symptom**: Game launches cleanly with zero errors, yet player input and
automation ticks never fire; log contains:
`SpawnActor failed because of collision at the spawn location ... for [Pawn]`.

**Verified Fix**:
- In your Pawn/Character constructor, set:
  ```cpp
  SpawnCollisionHandlingMethod = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
  ```
- Also ensure `EditorStartupMap` is a lightweight neutral map (never the target
  map you intend to delete and recreate via `-ExecutePythonScript`), while
  `GameDefaultMap` points to the playable showcase/game map.

---

## 8. Zero-Warning Material, Lumen & Ray-Tracing Hygiene

- **Nanite / ISM fallback warnings**: Automatically walk imported material folders
  and enable `used_with_instanced_static_meshes = True` on all materials and
  `used_with_nanite = True` on all non-translucent materials, then recompile &
  save. Zero fallback to default grey grid!
- **Lumen red on-screen warning (`Lumen surface cache atlas oversubscribed`)**:
  Increase `r.LumenScene.SurfaceCache.AtlasSize=4096` in `[SystemSettings]` and
  keep scene meshes cleanly modular.
- **Ray-Tracing resident memory red text (`exceeds 20% of budget`)**: That
  warning means resident RT geometry exceeded the 20% alert threshold (NOT VRAM
  exhaustion). Profile actual usage and size
  `r.RayTracing.ResidentGeometryMemoryPoolSizeInMB` cleanly rather than guessing.
- **Lumen vs. Lighting Overrides**: If your GameMode dynamically overrides
  `SkyLight` / `Moon` / `AutoExposure` on `BeginPlay` for a bright terrace or
  time-of-day system, guard standalone showcase maps so the global GameMode
  doesn't wash out carefully calibrated dark night scenes.

---

## 9. Fast Single-Process QA & Standalone Packaging

- **Single-Process Batch Capture**: Instead of cold-booting UE `N` times for `N`
  cameras (`35s × N`), add a lightweight command-line batch mode (e.g.,
  `-BatchDir=<dir>`) that cycles through all cameras in ONE process with a ~2.8s
  Lumen settle delay per shot (~20s total for 6 shots).
- **Standalone EXE + DLSS**: Always package with `RunUAT BuildCookRun -skipbuild
  -cook -iterativecooking -stage -pak -archive` after compiling the Win64 Game
  target, copy `nvngx_dlss.dll` into the packaged `Binaries/Win64` folder, and
  smoke-test the **packaged `.exe`** directly. Never deliver `.cmd` scripts.
- **Hardware Video Encoding**: When stitching captured frames into MP4 via
  `ffmpeg` on NVIDIA GPUs, check codec availability — many Windows builds omit
  `libx264` and encode 1080p at 500+ fps with `-c:v h264_nvenc -cq 19`.
