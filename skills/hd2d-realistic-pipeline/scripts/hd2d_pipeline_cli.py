# /// script
# requires-python = ">=3.10"
# dependencies = ["pillow>=10.0.0", "numpy>=1.26.0"]
# ///
"""hd2d_pipeline_cli.py — PolyHaven CC0 Fetcher & Automated Photorealistic HD-2D Audit CLI.

Follows workflow-skill-creator rules:
  - Uses `uv run` with PEP 723 inline dependencies (stdlib urllib for all HTTP calls).
  - Enforces cross-process file-lock rate limiting (1.0 req/s) + exponential backoff + RateLimitError.
  - Writes structured JSON results to `--output` (short status line only to stdout).
  - Fails loudly (exit code 1) on API errors or strict red-line audit violations — never fakes fallbacks.

Subcommands:
  fetch-polyhaven   Search & optionally download real CC0 HDRIs, matched PBR sets, or 3D models.
  audit-assets      Verify GLB/GLTF tri counts, UV2, PBR sizes, real HDRI presence, and anti-box rules.
  audit-sprites     Detect magenta fringe, edge clipping, normal Z-sign inversion, and atlas MiB cost.
  audit-benchmark   Verify uncapped GPU timings (no VSync clamp), pitch height parity & cutaway continuity.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import struct
import sys
import tempfile
import time
from pathlib import Path
from urllib import error as urllib_error
from urllib import parse as urllib_parse
from urllib import request as urllib_request

import numpy as np
from PIL import Image


class RateLimitError(Exception):
    """Raised when an external API rate limit (HTTP 429) persists after retries."""


class CrossProcessRateLimiter:
    """Cross-process polite rate limiter using a temp lock + timestamp file."""

    def __init__(self, key: str, requests_per_second: float = 1.0):
        self.min_interval = 1.0 / max(0.05, requests_per_second)
        tmp = Path(tempfile.gettempdir())
        self.lock_path = tmp / f"hd2d_ratelimit_{key}.lock"
        self.stamp_path = tmp / f"hd2d_ratelimit_{key}.stamp"
        self._last_local = 0.0

    def wait(self) -> None:
        # Acquire cross-process lock if available, fall back to local monotonic delay cleanly
        fh = open(self.lock_path, "a+b")
        try:
            self._lock_file(fh)
            now_wall = time.time()
            last_wall = 0.0
            if self.stamp_path.exists():
                try:
                    last_wall = float(self.stamp_path.read_text(encoding="utf-8").strip())
                except (OSError, ValueError):
                    last_wall = 0.0
            wait_wall = (last_wall + self.min_interval) - now_wall
            wait_mono = (self._last_local + self.min_interval) - time.monotonic()
            sleep_s = max(wait_wall, wait_mono)
            if sleep_s > 0.0:
                time.sleep(sleep_s)
            self._last_local = time.monotonic()
            try:
                self.stamp_path.write_text(f"{time.time():.6f}", encoding="utf-8")
            except OSError:
                pass
        finally:
            self._unlock_file(fh)
            fh.close()

    @staticmethod
    def _lock_file(fh) -> None:
        if os.name == "nt":
            import msvcrt
            fh.seek(0)
            while True:
                try:
                    msvcrt.locking(fh.fileno(), msvcrt.LK_NBLCK, 1)
                    return
                except OSError:
                    time.sleep(0.05)
        else:
            import fcntl
            fcntl.flock(fh.fileno(), fcntl.LOCK_EX)

    @staticmethod
    def _unlock_file(fh) -> None:
        try:
            if os.name == "nt":
                import msvcrt
                fh.seek(0)
                msvcrt.locking(fh.fileno(), msvcrt.LK_UNLCK, 1)
            else:
                import fcntl
                fcntl.flock(fh.fileno(), fcntl.LOCK_UN)
        except OSError:
            pass


class PolyHavenClient:
    """Polite stdlib client for https://api.polyhaven.com (CC0 HDRIs, PBR Textures, 3D Models)."""

    BASE_URL = "https://api.polyhaven.com"
    REQUESTS_PER_SECOND = 1.0  # Documented: no hard limit; default polite 1 req/s per skill rules
    USER_AGENT = "HD2DRealisticPipeline/1.0 (https://polyhaven.com; local-game-art-tool)"

    def __init__(self):
        self.limiter = CrossProcessRateLimiter("polyhaven", self.REQUESTS_PER_SECOND)

    def _get_bytes(self, url: str, retries: int = 3, timeout: int = 45) -> bytes:
        for attempt in range(retries):
            self.limiter.wait()
            req = urllib_request.Request(url)
            req.add_header("User-Agent", self.USER_AGENT)
            req.add_header("Accept", "application/json, */*")
            try:
                with urllib_request.urlopen(req, timeout=timeout) as resp:
                    return resp.read()
            except urllib_error.HTTPError as e:
                if e.code == 429:
                    wait = 2 ** attempt
                    print(f"Rate limited (429) on {url}, retrying in {wait}s ({attempt+1}/{retries})...", file=sys.stderr)
                    if attempt == retries - 1:
                        raise RateLimitError(
                            f"HTTP 429 Too Many Requests from {url} (rate limit {self.REQUESTS_PER_SECOND} req/s) after {retries} retries."
                        ) from e
                    time.sleep(wait)
                    continue
                if e.code >= 500:
                    wait = 2 ** attempt
                    print(f"Server error {e.code} on {url}, retrying in {wait}s ({attempt+1}/{retries})...", file=sys.stderr)
                    if attempt == retries - 1:
                        raise RuntimeError(f"Server error {e.code} from {url} after {retries} retries.") from e
                    time.sleep(wait)
                    continue
                try:
                    body = e.read().decode("utf-8", errors="replace")[:1000]
                except OSError:
                    body = str(e.reason)
                raise RuntimeError(f"HTTP {e.code} from {url}: {body}") from e
            except urllib_error.URLError as e:
                if attempt == retries - 1:
                    raise RuntimeError(f"Network failure connecting to {url} after {retries} attempts: {e}") from e
                wait = 2 ** attempt
                print(f"Connection error on {url}, retrying in {wait}s ({attempt+1}/{retries})...", file=sys.stderr)
                time.sleep(wait)
        raise RuntimeError(f"Exhausted retries for {url}")

    def get_json(self, path: str, params: dict | None = None) -> dict:
        url = f"{self.BASE_URL}{path}"
        if params:
            url = f"{url}?{urllib_parse.urlencode(params)}"
        return json.loads(self._get_bytes(url).decode("utf-8"))

    def download_file(self, url: str, dest: Path, expected_md5: str | None = None) -> dict:
        dest.parent.mkdir(parents=True, exist_ok=True)
        raw = self._get_bytes(url, timeout=90)
        actual_md5 = hashlib.md5(raw).hexdigest()
        if expected_md5 and actual_md5.lower() != expected_md5.lower():
            raise RuntimeError(f"MD5 mismatch for {url}: expected {expected_md5}, got {actual_md5}")
        dest.write_bytes(raw)
        return {"path": str(dest), "bytes": len(raw), "md5": actual_md5, "url": url}


def cmd_fetch_polyhaven(args: argparse.Namespace) -> dict:
    client = PolyHavenClient()
    asset_type = args.asset_type
    res_pref = args.resolution

    if args.asset_id:
        matches = [{"id": args.asset_id, "name": args.asset_id, "categories": [], "tags": []}]
    else:
        all_assets = client.get_json("/assets", params={"t": asset_type})
        tokens = [t.lower() for t in re.split(r"[\s,_-]+", args.query.strip()) if t]
        scored = []
        for slug, meta in all_assets.items():
            hay = " ".join([
                slug,
                str(meta.get("name", "")),
                " ".join(meta.get("categories", [])),
                " ".join(meta.get("tags", [])),
            ]).lower()
            score = sum(2 if t in slug.lower() else (1 if t in hay else 0) for t in tokens)
            if score > 0:
                scored.append((score, meta.get("download_count", 0), slug, meta))
        scored.sort(key=lambda x: (x[0], x[1]), reverse=True)
        matches = [
            {
                "id": slug,
                "name": meta.get("name", slug),
                "categories": meta.get("categories", []),
                "tags": meta.get("tags", [])[:8],
                "download_count": meta.get("download_count", 0),
            }
            for _, _, slug, meta in scored[: args.limit]
        ]

    downloaded = []
    if args.download_dir and matches:
        dl_root = Path(args.download_dir)
        for item in matches:
            slug = item["id"]
            files_manifest = client.get_json(f"/files/{slug}")
            entry = {"id": slug, "files": []}

            if asset_type == "hdris":
                hdri_node = files_manifest.get("hdri", {})
                chosen_res = res_pref if res_pref in hdri_node else next(iter(hdri_node.keys()), None)
                if chosen_res:
                    fmt_map = hdri_node[chosen_res]
                    fmt = "exr" if "exr" in fmt_map else ("hdr" if "hdr" in fmt_map else next(iter(fmt_map.keys()), None))
                    if fmt:
                        finfo = fmt_map[fmt]
                        dest = dl_root / f"{slug}_{chosen_res}.{fmt}"
                        entry["files"].append(client.download_file(finfo["url"], dest, finfo.get("md5")))

            elif asset_type == "textures":
                # Download full matched-source PBR stack: Diffuse, nor_gl, Rough/arm, Displacement!
                for chan in ("Diffuse", "nor_gl", "Rough", "arm", "Displacement", "AO"):
                    cnode = files_manifest.get(chan)
                    if not isinstance(cnode, dict):
                        continue
                    chosen_res = res_pref if res_pref in cnode else next(iter(cnode.keys()), None)
                    if not chosen_res:
                        continue
                    fmt_map = cnode[chosen_res]
                    fmt = "jpg" if "jpg" in fmt_map else ("png" if "png" in fmt_map else next(iter(fmt_map.keys()), None))
                    if fmt:
                        finfo = fmt_map[fmt]
                        dest = dl_root / slug / f"{slug}_{chan}_{chosen_res}.{fmt}"
                        entry["files"].append(client.download_file(finfo["url"], dest, finfo.get("md5")))

            elif asset_type == "models":
                gnode = files_manifest.get("gltf", {})
                chosen_res = res_pref if res_pref in gnode else next(iter(gnode.keys()), None)
                if chosen_res and "gltf" in gnode[chosen_res]:
                    ginfo = gnode[chosen_res]["gltf"]
                    base_dir = dl_root / slug
                    entry["files"].append(client.download_file(ginfo["url"], base_dir / f"{slug}.gltf", ginfo.get("md5")))
                    for rel_path, inc_info in ginfo.get("include", {}).items():
                        entry["files"].append(client.download_file(inc_info["url"], base_dir / rel_path, inc_info.get("md5")))

            downloaded.append(entry)

    return {
        "command": "fetch-polyhaven",
        "asset_type": asset_type,
        "query": args.query,
        "resolution": res_pref,
        "match_count": len(matches),
        "matches": matches,
        "downloaded": downloaded,
    }


def _parse_gltf_metrics(p: Path) -> dict:
    raw = p.read_bytes()
    if p.suffix.lower() == ".gltf":
        g = json.loads(raw.decode("utf-8"))
    else:
        if raw[:4] != b"glTF":
            return {"error": "invalid_glb_header"}
        clen, _ = struct.unpack_from("<II", raw, 12)
        g = json.loads(raw[20 : 20 + clen].decode("utf-8"))
    acc = g.get("accessors", [])
    tris = 0
    has_uv2 = False
    has_vc = False
    has_skin = bool(g.get("skins"))
    for mesh in g.get("meshes", []):
        for prim in mesh.get("primitives", []):
            attrs = prim.get("attributes", {})
            if "TEXCOORD_1" in attrs:
                has_uv2 = True
            if "COLOR_0" in attrs:
                has_vc = True
            if prim.get("mode", 4) != 4:
                continue
            if "indices" in prim:
                tris += acc[prim["indices"]]["count"] // 3
            elif "POSITION" in attrs:
                tris += acc[attrs["POSITION"]]["count"] // 3
    return {
        "tris": tris,
        "size_kb": round(p.stat().st_size / 1024.0, 1),
        "has_uv2": has_uv2,
        "has_vertex_color": has_vc,
        "has_skin": has_skin,
    }


def cmd_audit_assets(args: argparse.Namespace) -> dict:
    proj = Path(args.project_dir)
    if not proj.exists():
        raise RuntimeError(f"Project directory not found: {proj}")

    violations = []
    warnings = []

    # 1. Inspect 3D models (.glb / .gltf)
    models = []
    for ext in ("*.glb", "*.gltf"):
        for f in sorted(proj.rglob(ext)):
            if any(part in {".godot", "build", "captures"} for part in f.parts):
                continue
            m = _parse_gltf_metrics(f)
            rel = str(f.relative_to(proj))
            models.append({"file": rel, **m})
            # Flag suspiciously low-poly hero architecture/characters (excluding shadow proxies & tiny props)
            low_name = f.stem.lower()
            if (
                "shadow_proxy" not in low_name
                and "chest" not in low_name
                and "shrub" not in low_name
                and "table" not in low_name
                and m.get("tris", 0) < 1500
                and any(k in low_name for k in ("citadel", "castle", "tower", "bridge", "tavern", "hall", "forge", "knight", "hero"))
            ):
                violations.append(
                    f"LOW_POLY_HERO_MODEL: {rel} has only {m.get('tris', 0)} tris — likely raw primitive box/cylinder placeholder."
                )

    # 2. Inspect HDRI presence (.hdr / .exr)
    hdris = [
        str(f.relative_to(proj))
        for ext in ("*.hdr", "*.exr")
        for f in sorted(proj.rglob(ext))
        if ".godot" not in f.parts
    ]
    if not hdris:
        violations.append("MISSING_REAL_HDRI: No .hdr or .exr panorama found in project (Bodycam photographic sky rule).")

    # 3. Inspect PBR texture resolutions
    pbr_dir = proj / "assets" / "pbr"
    pbr_textures = []
    if pbr_dir.exists():
        for f in sorted(pbr_dir.iterdir()):
            if f.suffix.lower() not in {".jpg", ".jpeg", ".png", ".webp"}:
                continue
            with Image.open(f) as im:
                w, h = im.size
            pbr_textures.append({"file": f.name, "width": w, "height": h, "size_kb": round(f.stat().st_size / 1024.0, 1)})
            if min(w, h) < 1024:
                warnings.append(f"LOW_RES_PBR: assets/pbr/{f.name} is {w}x{h} (<1024px).")

    # 4. Scan GDScript / scene files for ProceduralSkyMaterial fallback & LightmapGI presence
    uses_procedural_sky = []
    uses_lightmap_gi = []
    uses_sdfgi = []
    uses_shadow_proxy = []
    for f in sorted(proj.rglob("*.gd")) + sorted(proj.rglob("*.tscn")):
        if any(part in {".godot", "build", "captures"} for part in f.parts):
            continue
        txt = f.read_text(encoding="utf-8", errors="ignore")
        rel = str(f.relative_to(proj))
        if "ProceduralSkyMaterial" in txt:
            uses_procedural_sky.append(rel)
        if "LightmapGI" in txt:
            uses_lightmap_gi.append(rel)
        if "sdfgi_enabled = true" in txt:
            uses_sdfgi.append(rel)
        if "SHADOW_CASTING_SETTING_SHADOWS_ONLY" in txt:
            uses_shadow_proxy.append(rel)

    if uses_procedural_sky and not hdris:
        violations.append(f"PROCEDURAL_SKY_FALLBACK: Uses ProceduralSkyMaterial in {uses_procedural_sky} without real HDRI.")
    if uses_sdfgi and not uses_lightmap_gi:
        warnings.append(f"SDFGI_WITHOUT_LIGHTMAP_BAKE: Uses runtime SDFGI in {uses_sdfgi} without LightmapGI baked scene.")

    # 5. Scan Python build tools for PIL polygon foliage drawing
    tools_dir = proj / "tools"
    if tools_dir.exists():
        for pyf in sorted(tools_dir.glob("*.py")):
            txt = pyf.read_text(encoding="utf-8", errors="ignore")
            if "ImageDraw" in txt and "leaf" in txt.lower():
                violations.append(f"PIL_DRAWN_FOLIAGE: {pyf.name} draws leaf textures with PIL ImageDraw instead of real scanned foliage.")

    return {
        "command": "audit-assets",
        "project_dir": str(proj),
        "summary": {
            "model_count": len(models),
            "total_unique_tris": sum(m.get("tris", 0) for m in models),
            "hdri_count": len(hdris),
            "pbr_texture_count": len(pbr_textures),
            "has_shadow_only_cutaway": bool(uses_shadow_proxy),
            "has_lightmap_gi": bool(uses_lightmap_gi),
            "violation_count": len(violations),
            "warning_count": len(warnings),
        },
        "violations": violations,
        "warnings": warnings,
        "hdris": hdris,
        "models": models,
        "pbr_textures": pbr_textures,
    }


def cmd_audit_sprites(args: argparse.Namespace) -> dict:
    sdir = Path(args.sprites_dir)
    if not sdir.exists():
        raise RuntimeError(f"Sprites directory not found: {sdir}")

    violations = []
    warnings = []
    items = []
    total_raw_mib = 0.0
    total_disk_kb = 0.0

    for f in sorted(sdir.glob("*.png")):
        im = Image.open(f).convert("RGBA")
        arr = np.asarray(im)
        h, w, _ = arr.shape
        raw_mib = (w * h * 4) / (1024.0 * 1024.0)
        disk_kb = f.stat().st_size / 1024.0
        total_raw_mib += raw_mib
        total_disk_kb += disk_kb

        r, g, b, a = arr[:, :, 0].astype(np.int16), arr[:, :, 1].astype(np.int16), arr[:, :, 2].astype(np.int16), arr[:, :, 3]
        opaque = a > 128
        op_cnt = int(opaque.sum())

        # Check residual magenta chroma-key pixels inside opaque region (ignore ORM where magenta = metallic!)
        is_orm = "orm" in f.stem.lower()
        is_normal = "normal" in f.stem.lower()
        magenta_px = 0
        if not is_orm and not is_normal and op_cnt > 0:
            mag = opaque & (r > 180) & (b > 180) & (g < 85) & ((r - g) > 80) & ((b - g) > 80)
            magenta_px = int(mag.sum())
            if magenta_px > 12:
                violations.append(f"MAGENTA_FRINGE: {f.name} has {magenta_px} residual magenta pixels.")

        # Check outer image border touching opaque pixels (clipping risk!)
        border_touch = int(opaque[0, :].sum() + opaque[-1, :].sum() + opaque[:, 0].sum() + opaque[:, -1].sum())
        if border_touch > 4 and not ("portrait" in f.stem.lower()):
            warnings.append(f"EDGE_CLIPPING_RISK: {f.name} has {border_touch} opaque pixels touching outer sheet boundary.")

        # Check Normal map blue-channel (Z facing camera) mean!
        normal_b_mean = None
        if is_normal and op_cnt > 0:
            normal_b_mean = round(float(b[opaque].mean()) / 255.0, 3)
            if normal_b_mean < 0.45:
                warnings.append(
                    f"INVERTED_NORMAL_Z_SUSPECTED: {f.name} mean blue channel is {normal_b_mean} (<0.45) — "
                    "Blender WORLD->CAMERA outputs -Z facing camera; confirm shader negates Z!"
                )

        items.append({
            "file": f.name,
            "width": w,
            "height": h,
            "raw_rgba8_mib": round(raw_mib, 2),
            "disk_kb": round(disk_kb, 1),
            "opaque_pixels": op_cnt,
            "magenta_pixels": magenta_px,
            "border_touch_pixels": border_touch,
            "normal_z_mean": normal_b_mean,
        })

    return {
        "command": "audit-sprites",
        "sprites_dir": str(sdir),
        "summary": {
            "sprite_count": len(items),
            "total_raw_rgba8_mib": round(total_raw_mib, 2),
            "total_disk_kb": round(total_disk_kb, 1),
            "violation_count": len(violations),
            "warning_count": len(warnings),
        },
        "violations": violations,
        "warnings": warnings,
        "sprites": items,
    }


def _center_luma(p: Path) -> float:
    arr = np.asarray(Image.open(p).convert("RGB"), dtype=np.float32) / 255.0
    h, w, _ = arr.shape
    roi = arr[int(h * 0.42) : int(h * 0.68), int(w * 0.36) : int(w * 0.64), :]
    luma = 0.2126 * roi[:, :, 0] + 0.7152 * roi[:, :, 1] + 0.0722 * roi[:, :, 2]
    return float(luma.mean())


def cmd_audit_benchmark(args: argparse.Namespace) -> dict:
    violations = []
    warnings = []
    findings = {}

    for label, path_str in [("900p", args.metrics_900p), ("1440p", args.metrics_1440p)]:
        if not path_str:
            continue
        p = Path(path_str)
        data = json.loads(p.read_text(encoding="utf-8"))
        eds = data.get("editions", {})
        meds = [float(v.get("median_ms", 0.0)) for v in eds.values() if "median_ms" in v]
        # Detect VSync-clamped timings (all editions clustered right at 16.5..16.8 ms!)
        if len(meds) >= 2 and all(16.45 <= m <= 16.85 for m in meds):
            violations.append(
                f"VSYNC_CLAMPED_BENCHMARK ({label}): All editions report {meds} ms — disable VSync before measuring GPU cost!"
            )
        over_budget = {k: v.get("median_ms") for k, v in eds.items() if float(v.get("median_ms", 0.0)) > 16.7}
        if over_budget:
            warnings.append(f"OVER_60FPS_BUDGET ({label}): Exceeds 16.7 ms target -> {over_budget}")

        # Camera pitch screen-height parity check
        cp = data.get("camera_pitch_check", {})
        if "24_5deg" in cp and "35_0deg" in cp:
            h1 = float(cp["24_5deg"].get("height_px", 0.0))
            h2 = float(cp["35_0deg"].get("height_px", 0.0))
            pct_diff = abs(h1 - h2) / max(1.0, h1) * 100.0
            findings["camera_height_parity"] = {"h_24_5": h1, "h_35_0": h2, "diff_pct": round(pct_diff, 2)}
            if pct_diff > 5.0:
                warnings.append(f"CAMERA_SCALE_MISMATCH: 24.5° ({h1}px) vs 35.0° ({h2}px) differs by {pct_diff:.1f}% (>5%).")
        findings[label] = eds

    if args.roof_closed and args.roof_open:
        l_closed = _center_luma(Path(args.roof_closed))
        l_open = _center_luma(Path(args.roof_open))
        delta = l_open - l_closed
        findings["cutaway_luma"] = {
            "closed": round(l_closed, 4),
            "open": round(l_open, 4),
            "delta": round(delta, 4),
        }
        if abs(delta) > 0.10:
            warnings.append(
                f"CUTAWAY_LUMA_JUMP: Indoor luminance shifted by {delta:+.4f} on roof toggle — verify SHADOWS_ONLY proxy & roof light seal."
            )

    return {
        "command": "audit-benchmark",
        "summary": {
            "violation_count": len(violations),
            "warning_count": len(warnings),
        },
        "violations": violations,
        "warnings": warnings,
        "findings": findings,
    }


def write_json(data: dict, out_path: str) -> None:
    p = Path(out_path)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Success! Audit/fetch data written to: {p}")


def main() -> None:
    parser = argparse.ArgumentParser(description="HD-2D Realistic Pipeline: PolyHaven CC0 Fetcher & QA Audit CLI")
    sub = parser.add_subparsers(dest="command", required=True)

    # 1. fetch-polyhaven
    p_fetch = sub.add_parser("fetch-polyhaven", help="Search & download real CC0 HDRIs, matched PBR sets, or 3D models")
    p_fetch.add_argument("--type", dest="asset_type", required=True, choices=["hdris", "textures", "models"])
    p_fetch.add_argument("--query", required=True, help="Search keywords (e.g. 'overcast', 'cobblestone', 'tree')")
    p_fetch.add_argument("--limit", type=int, required=True, help="Max assets to return/download (required, no silent cap)")
    p_fetch.add_argument("--resolution", default="2k", choices=["1k", "2k", "4k"])
    p_fetch.add_argument("--asset-id", default="", help="Exact PolyHaven asset slug to download directly")
    p_fetch.add_argument("--download-dir", default="", help="Directory to download files into (omit for search-only)")
    p_fetch.add_argument("--output", required=True, help="Output JSON report path")

    # 2. audit-assets
    p_aa = sub.add_parser("audit-assets", help="Audit 3D GLB/GLTF tri counts, PBR sizes, HDRI presence & red-lines")
    p_aa.add_argument("--project-dir", required=True, help="Game project root directory")
    p_aa.add_argument("--strict", action="store_true", help="Exit with code 1 if any blocking violation is found")
    p_aa.add_argument("--output", required=True, help="Output JSON report path")

    # 3. audit-sprites
    p_as = sub.add_parser("audit-sprites", help="Audit pixel sheets & Dead Cells Albedo/Normal/ORM sprite atlases")
    p_as.add_argument("--sprites-dir", required=True, help="Directory containing .png sprite sheets/atlases")
    p_as.add_argument("--strict", action="store_true", help="Exit with code 1 if any blocking violation is found")
    p_as.add_argument("--output", required=True, help="Output JSON report path")

    # 4. audit-benchmark
    p_ab = sub.add_parser("audit-benchmark", help="Verify uncapped GPU timings, camera height parity & cutaway continuity")
    p_ab.add_argument("--metrics-900p", default="", help="Path to 900p benchmark metrics JSON")
    p_ab.add_argument("--metrics-1440p", default="", help="Path to 1440p benchmark metrics JSON")
    p_ab.add_argument("--roof-closed", default="", help="Path to roof-closed interior PNG")
    p_ab.add_argument("--roof-open", default="", help="Path to roof-open interior PNG")
    p_ab.add_argument("--strict", action="store_true", help="Exit with code 1 if any blocking violation is found")
    p_ab.add_argument("--output", required=True, help="Output JSON report path")

    args = parser.parse_args()
    try:
        if args.command == "fetch-polyhaven":
            result = cmd_fetch_polyhaven(args)
        elif args.command == "audit-assets":
            result = cmd_audit_assets(args)
        elif args.command == "audit-sprites":
            result = cmd_audit_sprites(args)
        elif args.command == "audit-benchmark":
            result = cmd_audit_benchmark(args)
        else:
            print(f"Unknown command: {args.command}", file=sys.stderr)
            sys.exit(1)
    except (RateLimitError, RuntimeError, OSError, ValueError) as e:
        print(f"ERROR [{args.command}]: {e}", file=sys.stderr)
        sys.exit(1)

    write_json(result, args.output)
    if getattr(args, "strict", False) and result.get("summary", {}).get("violation_count", 0) > 0:
        print(
            f"STRICT AUDIT FAILED: {result['summary']['violation_count']} violation(s) recorded in {args.output}",
            file=sys.stderr,
        )
        sys.exit(1)


if __name__ == "__main__":
    main()
