# Spec-Coverage & Gap Matrix Template

Copy and fill out this matrix at **Gate 0** (before writing implementation code)
and update the final column at **Gate 3** (delivery).

## 1. Requirement Mapping Matrix

| # | Spec Requirement (Exact Source Ref) | Priority | Status (`NATIVE` / `AUTO-FETCH` / `BLOCKED`) | Exact Input / Tool Used | Verification Metric / Evidence |
|---|---|---|---|---|---|
| 1 | e.g., Real overcast HDRI lighting (Sec 01) | P0 | `AUTO-FETCH` | PolyHaven 4K `.exr` via CLI | `asset_audit.json` confirms `.exr` loaded, zero `ProceduralSkyMaterial` |
| 2 | e.g., High-to-low sculpted stone steps (Sec 01) | P0 | `NATIVE` | Blender Multires sculpt + bake normal | 4-view QC render + normal map inspection |
| 3 | e.g., Fixed-scene LightmapGI bake (Sec 03) | P0 | `BLOCKED` -> User Decision | Requires `.tscn` static bake pass | Luminance & bounce check with fill lights OFF |

## 2. Explicit Scope Exclusions / Pending Items

List anything from the user's spec that is **intentionally deferred** to a later
milestone so nothing is silently dropped:

- [ ] Item A — deferred because `[exact technical reason]`; planned for Milestone 2.
- [ ] Item B — awaiting user asset/engine choice.

## 3. Pre-Delivery Truth & Visual Sign-Off Checklist

- [ ] Every hero asset inspected individually before scene assembly (no clipping, no fringe, verified normal direction).
- [ ] Every rendered screenshot inspected at high resolution after final rebuild (no occluders, no bloom blowout, no indoor rain/moss leak).
- [ ] All performance timings captured with VSync **disabled** and post-warmup.
- [ ] Every claim in the final reply cross-checked word-for-word against raw JSON/report outputs.
- [ ] Honest "Not Yet Implemented / Known Bottlenecks" paragraph included.
