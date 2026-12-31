# Independent Read-Only QA & Anti-Fake Verification Rubric

The #1 cause of visual regression in AI-driven 3D projects is **Builder-Auditor
collusion** — letting the agent that generated the models/scripts grade its own
screenshots and declare them "photorealistic" or "3A quality".

This rubric enforces strict separation of duties, objective metrics, and radical
visual honesty.

---

## 1. Builder vs. Auditor Separation Rule

- **The Builder Agent** authors models, materials, levels, C++ code, and
  packaging. It **must never** issue the final PASS verdict on visual fidelity.
- **The Independent QA Auditor** runs in a **read-only** context (no file writes,
  no scene edits). It inspects only **ground-truth artifacts on disk**:
  1. Packaged standalone `.exe` binary, required runtime DLLs (e.g., `nvngx_dlss.dll`),
     and packaged `.exe` execution logs;
  2. Raw 1080p/1440p screenshots captured directly from the packaged `.exe` and
     1:1 side-by-side reference comparison sheets;
  3. Raw GLB/FBX asset metadata (real triangle counts, material slot counts,
     glass blend modes, texture resolutions, UV texel density);
  4. Raw frame-time / GPU-time CSVs (on an otherwise idle GPU);
  5. Live SHA-256 hashes of all protected baseline/legacy maps.

---

## 2. Hard Technical Gate (Zero-Tolerance — Any Failure = FAIL)

Every milestone must pass ALL of the following before visual sign-off:

| Check | Pass Criterion |
| :--- | :--- |
| **Deliverable Format** | Standalone packaged Win64 `.exe` exists, launches without `.cmd` wrappers, exits cleanly (`ExitCode = 0`) |
| **Runtime Stability** | `0` Crashes, `0` Fatal errors, `0` Ensures, `0` GC assertions, `0` Pawn spawn failures |
| **Material / Rendering Logs** | `0` `missing usage flag Nanite`, `0` `missing usage flag InstancedStaticMeshes`, `0` `Lumen surface cache atlas oversubscribed` |
| **Upscaler / Renderer** | Expected RHI (DX12 SM6) & DLSS/TSR active and verified in packaged log (`DLSS evaluate OK`) |
| **Legacy Baseline Protection** | Live SHA-256 hashes of all protected reference/legacy `.umap` files match baseline 100% |
| **Asset Honesty Audit** | Actual exported GLB/mesh triangle counts, material counts, and glass translucency match reported numbers (no "high-poly" claims on 9k-tri opaque-glass meshes) |

---

## 3. Two-Axis Visual Gate: Clarity vs. Realism + Walk-Up Integrity

Always evaluate **Clarity** and **Realism** separately — fixing blurriness into
a sharp, sterile plastic architectural model is still a failure.

### Required Capture Matrix Per Hero Scene
1. **Daylight Structural Check (Neutral Overcast)**: Inspect floor heights,
   door/window proportions, chamfered edges, wall thickness, and contact with
   ground **before** night lighting hides defects.
2. **Reference-Matched Fixed Shot (1:1 Side-by-Side)**: Left = original 4K real
   photo; Right = packaged `.exe` real-time render at matching focal length and
   camera height.
3. **Close-Up Craft Shot (`0.5–1.5 m`)**: Walk right up to hero props, railings,
   signage, vehicles, and shopfronts to verify real 3D geometry, non-mirrored
   text, glass depth, and PBR micro-roughness (catches "flat photo stickers").
4. **Lateral Parallax Check (`A/D` Strafe `5–50 m`)**: Move sideways along the
   street or waterfront to confirm real foreground/midground/background depth
   separation and zero 2D-wallpaper lockstep movement.
5. *(Optional Reference Ceiling)* **UE5 Path Tracer Still (`64 spp`)**: Compare
   real-time Lumen vs. offline Path Tracer on the same camera to distinguish
   **asset/material defects** from **real-time lighting limits**.

---

## 4. Per-Scene Honesty Scorecard & Flaw Checklist

For every scene, the Independent QA Auditor must explicitly check and report:

- [ ] **No 2D Cardboard Midground**: Do bridges, boats, water reflections, and
      midground buildings exhibit true 3D depth and parallax?
- [ ] **True Metric Scale**: Are floor heights (`2.8–3.2 m`), steps, railings,
      vehicles, and doors proportional (no stretched 14 m floors)?
- [ ] **Un-Mirrored Readable Text**: Do all signs, plaques, and license plates
      read cleanly left-to-right with zero mirroring or clipping?
- [ ] **Lighting & Shadow Discipline**: Are dark night areas genuinely dark with
      natural indirect bounce (neither pitch-black crushed voids nor washed-out
      ambient grey / blown-out white clipping)?
- [ ] **Ground Contact & Seams**: Zero floating trees/props, zero hovering
      bridges, zero bright horizon seams where skyline meets water.
- [ ] **Surface Micro-Life**: Dry vs. wet roughness variation, grime/wear, cables,
      pipes, foliage, and authentic local storytelling clutter (never sterile
      clean boxes).

### Reporting Standard (Anti-Exaggeration Rule)
- **Never** label a prototype "photorealistic", "movie-grade", or "AAA finished"
  if any checklist item above has an open defect.
- Always split verdicts cleanly:
  - **Technical / Packaging / Log Gate**: `PASS` or `FAIL` (with exact counts).
  - **Visual Fidelity Gate**: `PASS` / `PASS WITH CAVEATS` / `FAIL`, followed by
    an explicit, bulleted list of **every remaining flaw per scene** so the user
    can make an informed decision on whether to polish further or advance to the
    next stage.
