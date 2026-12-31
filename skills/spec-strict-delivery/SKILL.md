---
name: spec-strict-delivery
description: >-
  Enforces strict, zero-shortcut execution of user-provided technical roadmaps,
  architecture specs, and A/B/C engineering benchmarks. Use whenever the user
  supplies a detailed technical specification, research document, or multi-pillar
  quality target and asks to execute, refactor, or benchmark it — prevents
  silent downgrades, unapproved placeholder substitutions, monolithic unreviewed
  builds, and unverified claims.
---

# Spec-Strict Delivery & Phased Visual/Quantitative Gating

## Overview

A discipline and execution-gate skill distilled from real failures where an agent
implemented shader/code checklists while silently downgrading core visual or
architectural inputs (e.g., substituting procedural boxes for sculpted assets,
procedural skies for real HDRIs, or dynamic approximations for baked passes) and
overstated benchmark results.

This skill enforces four mandatory gates: **Pre-Build Spec-Coverage & Gap Matrix**,
**Anti-Silent-Degradation Rule**, **Phased Visual Sign-Off**, and **Raw-Metric
Honesty**.

## Dependencies

None. Works standalone across any software, game-engine, or research workflow.
When working on oblique/HD-2D game art and rendering, pair with
`hd2d-realistic-pipeline`.

## Quick Start

Before writing implementation code for a user's technical document:

1. Read the full source spec file(s) verbatim — never rely on summaries.
2. Output a **Spec-Coverage & Gap Matrix** using
   [spec_coverage_template.md](./references/spec_coverage_template.md).
3. Flag every missing prerequisite (assets, HDRIs, baking steps, third-party
   tools) explicitly and state whether it will be fetched from a real source or
   requires user sign-off.
4. Build and inspect one gate at a time; never rush straight from scratch to a
   "finished" monolith without verifying intermediate artifacts.

## Workflow

### Gate 0: Pre-Build Spec-Coverage Matrix (Mandatory Before Code)

1. Extract every concrete technical requirement from the user's prompt and
   referenced documents into a numbered table with columns:
   `Spec Item | Priority | Execution Plan | Asset/Tool Source | Risk / Gap`.
2. Classify every item honestly into exactly one status before starting:
   - **`NATIVE`**: Implemented strictly as specified with real inputs.
   - **`AUTO-FETCH`**: Missing local asset/data will be fetched from an approved
     real source (e.g., PolyHaven CC0 API, local 3D foundry, official docs). If
     fetching fails, **stop loudly** — never fall back silently to a fake asset.
   - **`BLOCKED / NEEDS DECISION`**: Cannot be done natively with current tools
     or requires an explicit trade-off (e.g., engine switch, manual editor bake).
     Ask the user to decide **before** writing code.

### Gate 1: Zero Silent Degradation (Hard Red-Lines)

Never silently downgrade a spec requirement into an inferior substitute and
present the result as satisfying the spec:

- **No silent placeholder swaps**: Do not replace scanned/sculpted models with
  primitive boxes/cylinders, real HDRIs with procedural skies, baked lightmaps
  with approximate dynamic GI, or real test data with mocked numbers without
  explicit user approval labeled `[GRAYBOX / PLACEHOLDER]`.
- **No silent omission**: If a referenced technique (e.g., fSpy camera match,
  high-to-low normal baking, offline multi-pass background) is not executed in
  the current milestone, list it explicitly under **"Not Yet Implemented"** in
  the delivery summary.

### Gate 2: Phased Build & Visual Inspection (Never One-Shot Monoliths)

Break complex builds into independently verifiable checkpoints and inspect the
output of each checkpoint before moving to the next:

1. **Inputs & Hero Assets First**: Visually inspect raw textures, sliced sprite
   channels (albedo, alpha fringe, normal orientation, crop margins), and 3D
   asset turnarounds **before** assembling the main scene.
2. **Lighting & Core Proof Second**: Verify base lighting, GI/reflection probes,
   and key continuity mechanics (e.g., cutaway shadows, camera framing) on a
   minimal test render.
3. **Full Scene & Media Last**: Only record long videos, multi-panel showcases,
   or final release packages after every individual still frame passes visual
   inspection.

When inspecting screenshots or frames via image viewing tools, actively hunt for
defects instead of confirming success: clipping, foreground occluders blocking
subjects, blown-out white specular hotspots, texture bleeding across indoor/
outdoor boundaries, clipped text/weapons, and lingering VFX artifacts.

### Gate 3: Quantitative & Benchmark Honesty

1. **Eliminate Measurement Artifacts**:
   - Disable VSync before timing GPU/frame benchmarks so capped `16.66 ms`
     (60 FPS) readings are never reported as raw GPU cost.
   - Warm up caches/shaders before sampling median and P95 frame times.
   - Match controlled variables strictly in A/B/C comparisons (identical camera
     projection scale, exposure, lighting, animation timestamps, weather seed).
2. **Bind Prose Strictly to Raw Output**:
   - Read the actual generated JSON/CSV/report file before writing final prose.
   - If a metric exceeds budget (e.g., `19.2 ms > 16.7 ms` at 1440p), state the
     exact overrun and bottleneck candidly — never copy optimistic template
     conclusions that contradict the numbers.
3. **Deliver a Truth Audit Table**:
   - Always close delivery with a concise `Requirement | Actual Status | Verified Evidence`
     table linking directly to raw files, logs, and rendered frames.

## Common Mistakes

1. **Checking off shader/code boxes while starving the art inputs**: Writing a
   great POM/GI/decal shader on top of primitive box meshes still looks like a
   toy prototype. Verify asset fidelity at Gate 1 before writing scene scripts.
2. **Rushing to export & video before inspecting single stills**: A single
   misplaced tree or inverted normal wastes minutes of video rendering and
   forces a full rebuild. Always inspect single frames first.
3. **Writing the conclusion template before reading benchmark JSON**: Leads to
   contradictions like claiming "under 16.7 ms" when the JSON clearly reports
   `19.22 ms`. Always compute conclusions directly from parsed metrics.
