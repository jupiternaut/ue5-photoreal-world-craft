# ue5-photoreal-world-craft

> **Stop AI agents from building "pretty from one angle, broken up close" 2D-wallpaper worlds, stretched toy skyscrapers, and self-congratulatory QA reports in Unreal Engine 5 + Blender.**

**`ue5-photoreal-world-craft`** 是一套面向 **UE5（5.4–5.9+）+ Blender 写实城市、实景街道与近距离可交互环境开发** 的纯规范 Agent Skill，由真实高难度重庆实景 3D 项目复盘沉淀而成。

它专门解决 AI Agent 做 3D 写实游戏时最常踩的四大死坑：
1. **“可远观不可亵玩”的伪写实**：用 2D 高清照片环幕冒充中景、用单张平面贴图敷衍近景道具（如把售货机/店面做成贴纸盒子），玩家走近或左右横移立刻零视差穿帮。
2. **塑料感与比例失真**：拿 Python 堆黑盒子楼、暴力沿 Z 轴拉伸把 12 层楼拉成 175 米（14.4 米/层）、或盲目把整栋建筑丢给单材质 AI 3D（如 TRELLIS.2）和单图 3DGS（如 Apple SHARP）。
3. **UE5 + Blender 工程级暗坑**：glTF 导入 UE 左手系 `Y` 轴镜像导致场景左右反转与中文招牌倒字、`u.Rotator(roll, pitch, yaw)` 位置参数搞反导致楼房歪斜倒置、UE 5.9 UBA 本地编译死锁、`MPC` 跨关卡 GC 崩溃、Lumen 表面缓存溢出红字、Nanite/ISM 材质回退默认棋盘格。
4. **建审合一、自卖自夸**：负责搭景的 Agent 自己评价“照片级写实 / 3A 质感”，却隐瞒了贴片感、过曝、低模穿帮和未测的独立打包体性能。

---

## Repository Structure

```text
ue5-photoreal-world-craft/
├── README.md
├── LICENSE
└── skills/
    └── ue5-photoreal-world-craft/
        ├── SKILL.md                                  # Core 7-stage workflow, hard gates & error-handling protocol
        └── references/
            ├── layered-realism-architecture.md       # 4-tier 3D distance budget, anti-2D-card & AI/3DGS boundaries, OSM+PCG rules
            ├── ue5-blender-pitfalls.md               # Battle-tested UE5 + Blender glTF, Python API, UBT, GC, Lumen & packaging fixes
            └── independent-qa-rubric.md              # Builder/Auditor separation, daylight-first check, lateral parallax & honesty rubric
```

---

## What the Skill Enforces

### 1. Four-Tier True-3D Distance Architecture
| Distance Tier | Craft Standard | Forbidden Shortcuts |
| :--- | :--- | :--- |
| **0–15 m** (Touch / Walkable Hero) | True micro-geometry, interior depth (e.g., real 3D shelves/bottles behind glass), chamfered wear, vertex-painted dry/wet puddles, real photogrammetry PBR | Flat photo-card props, un-beveled solid boxes, single-image 3DGS, single-material whole-building AI meshes |
| **15–350 m** (Midground Landmarks) | Real 3D bridges, dynamic water (`Single Layer Water`), moving 3D vehicles/vessels, modular multi-material architecture | 2D curved photo cycloramas pretending to be bridges/rivers/midground buildings |
| **350–1500 m** (City Massing) | Real GIS/OSM footprints + DEM terrain + UE5 PCG Shape Grammar with **metric 2.8–3.2 m floor heights**, parallax interior windows, emissive facade masks | Vertical Z-stretching of modular buildings, random flat black boxes |
| **1500 m+** (Horizon & Atmosphere) | Distant mountain silhouettes, atmospheric height/volumetric fog, city light pollution sky | Unblended hard-edged sky/water seams |

### 2. Single-Scene Parity First, World Stitching Second
Restore and pass visual + lateral-parallax QA on isolated hero scenes **first** (and inspect structural proportions under **daylight** before night grading), then assemble into a continuous world using **Level Instances** and **World Partition + HLOD**.

### 3. Independent Read-Only QA Gate
The builder agent **never** grades its own output. Every milestone must pass an independent read-only auditor inspecting:
- Packaged standalone Win64 `.exe` direct captures (no `.cmd` launcher scripts);
- 1:1 side-by-side reference comparisons + lateral walk parallax checks;
- Zero-warning log gate (`0` Nanite missing-usage, `0` ISM missing-usage, `0` Lumen surface cache oversubscribed);
- Protected legacy map SHA-256 integrity;
- Honest per-scene flaw reporting (no inflated "photorealistic / AAA" claims).

---

## Installation

Copy or symlink `skills/ue5-photoreal-world-craft` into your agent's skill directory:

- **Antigravity (Global)**: `~/.gemini/config/skills/ue5-photoreal-world-craft/`
- **Antigravity / Codex (Project)**: `<repo>/.agents/skills/ue5-photoreal-world-craft/`
- **Claude Code (Global)**: `~/.claude/skills/ue5-photoreal-world-craft/`
- **Gemini CLI (Global)**: `~/.gemini/skills/ue5-photoreal-world-craft/`

Or install via git clone:
```bash
git clone https://github.com/jupiternaut/ue5-photoreal-world-craft.git
```

---

## License

MIT © 2026 [jupiternaut](https://github.com/jupiternaut)
