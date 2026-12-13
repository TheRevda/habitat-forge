from contextlib import closing
import json, math, os, sqlite3, struct, subprocess, tempfile, unittest, zlib
from pathlib import Path
from habitat.pipeline import build, audit, terrain, placements, slope_at

NATIVE = Path(os.environ.get("HABITAT_NATIVE", "Build/habitat_erosion.exe")).resolve()


class PipelineTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.root = Path(cls.tmp.name)
        cls.folder = build(cls.root, NATIVE, 2026, "marsh", 127, 16, 30)
        cls.h = list(struct.unpack("<16129f", (cls.folder / "height.f32").read_bytes()))

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_seed_and_preset(self):
        a = terrain(17, 4, "marsh")
        self.assertEqual(a, terrain(17, 4, "marsh"))
        self.assertNotEqual(a, terrain(17, 5, "marsh"))
        self.assertNotEqual(a, terrain(17, 4, "highland"))

    def test_mass_and_smoothing(self):
        stats = json.loads((self.folder / "erosion.json").read_text())
        self.assertLess(
            abs(stats["mass_after_float32"] - stats["mass_before"])
            / stats["mass_before"],
            1e-7,
        )
        before = struct.unpack("<16129f", (self.folder / "input.f32").read_bytes())
        rough = lambda h: sum(
            (h[i] - h[i - 1]) ** 2 for i in range(1, len(h)) if i % 127
        )
        self.assertLess(rough(self.h), rough(before))

    def test_heightmap_round_trip(self):
        data = (self.folder / "landscape.png").read_bytes()
        self.assertEqual(data[:8], b"\x89PNG\r\n\x1a\n")
        cursor = 8
        compressed = b""
        while cursor < len(data):
            size = struct.unpack_from(">I", data, cursor)[0]
            kind = data[cursor + 4 : cursor + 8]
            payload = data[cursor + 8 : cursor + 8 + size]
            self.assertEqual(
                zlib.crc32(kind + payload) & 0xFFFFFFFF,
                struct.unpack_from(">I", data, cursor + 8 + size)[0],
            )
            if kind == b"IHDR":
                self.assertEqual(
                    struct.unpack(">IIBBBBB", payload), (127, 127, 16, 0, 0, 0, 0)
                )
            if kind == b"IDAT":
                compressed += payload
            cursor += size + 12
        raw = zlib.decompress(compressed)
        decoded = []
        for row in range(127):
            self.assertEqual(raw[row * 255], 0)
            decoded.extend(
                (v - 32768) / 400
                for v in struct.unpack_from(">127H", raw, row * 255 + 1)
            )
        self.assertLessEqual(max(abs(a - b) for a, b in zip(decoded, self.h)), 0.001251)

    def test_obj_geometry(self):
        lines = (self.folder / "terrain.obj").read_text().splitlines()
        v = [list(map(float, l.split()[1:])) for l in lines if l.startswith("v ")]
        f = [l for l in lines if l.startswith("f ")]
        self.assertEqual(len(v), 16129)
        self.assertEqual(len(f), 31752)
        self.assertEqual(v[0][:2], [-12600, -12600])
        self.assertEqual(v[-1][:2], [12600, 12600])
        self.assertLess(max(abs(p[2] / 100 - h) for p, h in zip(v, self.h)), 0.000006)
        self.assertEqual(f[0], "f 1 2 129")

    def test_placement_constraints(self):
        points = json.loads((self.folder / "placements.json").read_text())
        self.assertGreater(len(points), 0)
        self.assertEqual(points, placements(self.h, 127, 2, 16, 2026))
        for i, p in enumerate(points):
            self.assertGreaterEqual(p["z"], 17)
            self.assertLessEqual(p["slope"], 0.34)
            for q in points[:i]:
                self.assertGreaterEqual(
                    math.hypot(p["x"] - q["x"], p["y"] - q["y"]), 12
                )

    def test_sql_and_audit(self):
        self.assertEqual(audit(self.folder), [])
        with closing(sqlite3.connect(self.root / "builds.sqlite")) as db:
            self.assertEqual(db.execute("select count(*) from builds").fetchone()[0], 1)
            self.assertEqual(
                db.execute("select count(*) from placements").fetchone()[0],
                len(json.loads((self.folder / "placements.json").read_text())),
            )
            self.assertEqual(db.execute("pragma foreign_key_check").fetchall(), [])
        path = self.folder / "placements.json"
        original = path.read_bytes()
        try:
            path.write_bytes(original + b" ")
            self.assertEqual(audit(self.folder), ["placements.json"])
        finally:
            path.write_bytes(original)

    def test_reject_invalid_configuration(self):
        for config in [
            dict(n=128),
            dict(seed=-1),
            dict(water=float("nan")),
            dict(rounds=-1),
        ]:
            with self.assertRaises(ValueError):
                build(self.root, NATIVE, **config)

    def test_native_rejects_invalid_payload(self):
        bad = self.root / "bad.f32"
        bad.write_bytes(b"\0" * 4)
        result = subprocess.run(
            [
                str(NATIVE),
                str(bad),
                str(self.root / "bad-out.f32"),
                "3",
                "1",
                "2",
                ".18",
                str(self.root / "bad.json"),
            ],
            capture_output=True,
        )
        self.assertNotEqual(result.returncode, 0)
        self.assertFalse((self.root / "bad-out.f32").exists())


if __name__ == "__main__":
    unittest.main()
