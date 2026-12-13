from contextlib import closing
import datetime as dt
import hashlib
import json
import math
import random
import sqlite3
import struct
import subprocess
import zlib
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def noise(x, y, seed):
    def at(a, b):
        v = (a * 374761393 + b * 668265263 + seed * 1442695041) & 0xFFFFFFFF
        v = ((v ^ (v >> 13)) * 1274126177) & 0xFFFFFFFF
        return ((v ^ (v >> 16)) & 0xFFFFFFFF) / 0xFFFFFFFF

    ix, iy = math.floor(x), math.floor(y)
    u = x - ix
    v = y - iy
    u = u * u * (3 - 2 * u)
    v = v * v * (3 - 2 * v)
    return (at(ix, iy) * (1 - u) + at(ix + 1, iy) * u) * (1 - v) + (
        at(ix, iy + 1) * (1 - u) + at(ix + 1, iy + 1) * u
    ) * v


def terrain(n, seed, preset):
    """Return meter elevations in row-major order; +Y points north."""
    if preset not in ("marsh", "highland"):
        raise ValueError("unknown preset")
    result = []
    for y in range(n):
        for x in range(n):
            u = x / (n - 1)
            v = y / (n - 1)
            f = sum(
                noise(u * freq, v * freq, seed + i * 19) * amp
                for i, (freq, amp) in enumerate(
                    [(2, 17), (4, 8), (8, 4), (16, 2), (32, 1)]
                )
            )
            basin = 12 * ((u - 0.5) ** 2 + (v - 0.5) ** 2)
            channel = math.exp(-(((u - 0.48 - 0.12 * math.sin(v * 7)) / 0.12) ** 2))
            result.append(
                max(
                    0.1,
                    3
                    + f
                    + basin
                    - channel * (9 if preset == "marsh" else 2)
                    + (
                        12 * abs(math.sin(u * 5 + v * 2)) if preset == "highland" else 0
                    ),
                )
            )
    return result


def slope_at(h, n, x, y, spacing):
    dx = (h[y * n + min(n - 1, x + 1)] - h[y * n + max(0, x - 1)]) / (
        spacing * (2 if 0 < x < n - 1 else 1)
    )
    dy = (h[min(n - 1, y + 1) * n + x] - h[max(0, y - 1) * n + x]) / (
        spacing * (2 if 0 < y < n - 1 else 1)
    )
    return math.hypot(dx, dy)


def placements(h, n, spacing, water, seed):
    """Choose repeatable, separated dry-ground candidates, not prop instances."""
    candidates = list(range(n * n))
    random.Random(seed).shuffle(candidates)
    points = []
    for index in candidates:
        x, y = index % n, index // n
        slope = slope_at(h, n, x, y, spacing)
        height = h[index]
        if (
            x < 2
            or y < 2
            or x > n - 3
            or y > n - 3
            or height < water + 1.0
            or slope > 0.34
        ):
            continue
        px = (x - (n - 1) / 2) * spacing
        py = (y - (n - 1) / 2) * spacing
        if all((px - p["x"]) ** 2 + (py - p["y"]) ** 2 >= 12**2 for p in points):
            points.append({"x": px, "y": py, "z": height, "slope": slope})
        if len(points) >= 110:
            break
    return points


def png16(path, h, n, zscale=32):
    """Write grayscale 16-bit PNG using Unreal Landscape height codes."""
    values = [round(32768 + height * 100 * 128 / zscale) for height in h]
    if any(v < 0 or v > 65535 for v in values):
        raise ValueError("height exceeds landscape Z scale")
    raw = b"".join(
        b"\0" + struct.pack(">" + str(n) + "H", *values[y * n : (y + 1) * n])
        for y in range(n)
    )

    def chunk(kind, data):
        return (
            struct.pack(">I", len(data))
            + kind
            + data
            + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)
        )

    Path(path).write_bytes(
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", struct.pack(">IIBBBBB", n, n, 16, 0, 0, 0, 0))
        + chunk(b"IDAT", zlib.compress(raw, 9))
        + chunk(b"IEND", b"")
    )


def obj(path, h, n, spacing):
    with Path(path).open("w", encoding="ascii", newline="\n") as f:
        f.write("# Habitat Forge; centimeters, Z up; +X east, +Y north\n")
        for y in range(n):
            for x in range(n):
                f.write(
                    f"v {(x-(n-1)/2)*spacing*100:.3f} {(y-(n-1)/2)*spacing*100:.3f} {h[y*n+x]*100:.3f}\n"
                )
        for y in range(n - 1):
            for x in range(n - 1):
                a = y * n + x + 1
                b = a + 1
                c = a + n
                d = c + 1
                f.write(f"f {a} {b} {d}\nf {a} {d} {c}\n")


def build(
    destination,
    native,
    seed=2026,
    preset="marsh",
    n=127,
    water=13.0,
    rounds=90,
    spacing=2.0,
):
    if n not in (127, 253):
        raise ValueError("supported landscape grids: 127 or 253")
    if (
        not 0 <= seed <= 2147483647
        or not 0 <= rounds <= 2000
        or not math.isfinite(water)
        or not math.isfinite(spacing)
        or spacing <= 0
    ):
        raise ValueError("invalid build configuration")
    destination = Path(destination).resolve()
    destination.mkdir(parents=True, exist_ok=True)
    native = Path(native).resolve()
    native_hash = digest(native)
    build_id = str(uuid.uuid4())
    out = destination / build_id
    out.mkdir()
    config = {
        "grid": n,
        "spacing_m": spacing,
        "water_m": water,
        "rounds": rounds,
        "repose": 0.18,
        "z_scale": 32,
    }
    h = terrain(n, seed, preset)
    (out / "input.f32").write_bytes(struct.pack("<" + str(n * n) + "f", *h))
    subprocess.run(
        [
            str(native),
            str(out / "input.f32"),
            str(out / "height.f32"),
            str(n),
            str(rounds),
            str(spacing),
            ".18",
            str(out / "erosion.json"),
        ],
        check=True,
        capture_output=True,
        text=True,
    )
    h = list(struct.unpack("<" + str(n * n) + "f", (out / "height.f32").read_bytes()))
    points = placements(h, n, spacing, water, seed)
    slopes = [slope_at(h, n, x, y, spacing) for y in range(n) for x in range(n)]
    metrics = {
        "min_m": min(h),
        "max_m": max(h),
        "mean_slope": sum(slopes) / len(slopes),
        "water_fraction": sum(v < water for v in h) / len(h),
        "placements": len(points),
    }
    scene = {
        "seed": seed,
        "preset": preset,
        "grid": n,
        "spacing": spacing,
        "water": water,
        "heights": [round(v, 5) for v in h],
        "points": points,
        "metrics": metrics,
    }
    (out / "scene.js").write_text(
        "window.HABITAT_SCENE=" + json.dumps(scene, separators=(",", ":")) + ";\n",
        encoding="utf-8",
    )
    for name in ["index.html", "app.js"]:
        (out / name).write_bytes((ROOT / "preview" / name).read_bytes())
    png16(out / "landscape.png", h, n)
    obj(out / "terrain.obj", h, n, spacing)
    (out / "placements.json").write_text(json.dumps(points, indent=2) + "\n")
    (out / "landscape-import.json").write_text(
        json.dumps(
            {
                "grid": n,
                "components_per_axis": (n - 1) // 126,
                "sections_per_component": 4,
                "quads_per_section": 63,
                "xy_scale_cm": spacing * 100,
                "z_scale": 32,
                "height_zero_code": 32768,
                "row_zero": "negative Y; north at positive Y",
                "encoding": "16-bit grayscale PNG; no vertical flip",
            },
            indent=2,
        )
        + "\n"
    )
    files = [p for p in sorted(out.iterdir()) if p.is_file()]
    manifest = {p.name: {"sha256": digest(p), "bytes": p.stat().st_size} for p in files}
    (out / "manifest.json").write_text(
        json.dumps(
            {
                "build_id": build_id,
                "seed": seed,
                "preset": preset,
                "config": config,
                "native_sha256": native_hash,
                "metrics": metrics,
                "artifacts": manifest,
            },
            indent=2,
        )
        + "\n"
    )
    with closing(sqlite3.connect(destination / "builds.sqlite")) as db, db:
        db.executescript((ROOT / "habitat/schema.sql").read_text())
        db.execute(
            "INSERT INTO builds VALUES (?,?,?,?,?,?,?,?)",
            (
                build_id,
                dt.datetime.now(dt.timezone.utc).isoformat(),
                seed,
                preset,
                json.dumps(config),
                json.dumps(metrics),
                native_hash,
                str(out),
            ),
        )
        db.executemany(
            "INSERT INTO artifacts VALUES (?,?,?,?)",
            [(build_id, name, v["sha256"], v["bytes"]) for name, v in manifest.items()],
        )
        db.executemany(
            "INSERT INTO placements VALUES (?,?,?,?,?,?)",
            [
                (build_id, i, p["x"], p["y"], p["z"], p["slope"])
                for i, p in enumerate(points)
            ],
        )
    return out


def audit(folder):
    folder = Path(folder).resolve()
    manifest = json.loads((folder / "manifest.json").read_text())
    errors = []
    for name, expected in manifest["artifacts"].items():
        path = (folder / name).resolve()
        if (
            path.parent != folder
            or not path.is_file()
            or digest(path) != expected["sha256"]
        ):
            errors.append(name)
    return errors
