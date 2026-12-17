import hashlib
import json
import os
import subprocess
import tempfile
import unittest
from pathlib import Path

from musecli.cli import validate
from musecli.queueweb import check
from musecli.web import Web


class TestQueue(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name)
        self.s = json.loads(Path("examples/giz.json").read_text())
        self.folder = self.home / "jobs" / self.s["name"]
        self.folder.mkdir(parents=True)
        self.folder.parent.chmod(0o700)

    def call(self, *args):
        return subprocess.run(
            ["musecli", *args],
            check=False,
            input=json.dumps(self.s),
            text=True,
            capture_output=True,
            env=dict(os.environ, MUSECLI_HOME=str(self.home)),
            timeout=10,
        )

    def state(self, items):
        (self.folder / "state.json").write_text(
            json.dumps({"spec": self.s, "items": items})
        )

    def test_isolation(self):
        self.state({})
        for alias in ["ana", "bia"]:
            r = self.call("status", "estudio01", "--profile", alias)
            self.assertIn("Projeto inexistente", r.stderr)
            folder = self.home / "profiles" / alias
            for name in ("profile", "jobs"):
                self.assertTrue((folder / name).is_dir())
                if os.name != "nt":
                    self.assertEqual((folder / name).stat().st_mode & 0o777, 0o700)
        self.assertEqual(self.call("status", "estudio01").returncode, 0)

    def test_bad_profile(self):
        for alias in ["../", "a/b", ".", ""]:
            self.assertNotEqual(self.call("plan", "--profile", alias).returncode, 0)

    def test_login_rejects_pipe(self):
        self.assertIn("interativo", self.call("login").stderr)

    @unittest.skipIf(os.name == "nt", "Unix mode bits only")
    def test_shared_folder_blocked(self):
        self.home.chmod(0o755)
        self.assertIn("privado", self.call("status", "estudio01").stderr)

    def test_reference_requires_consent(self):
        self.s["shots"][0]["ref"] = "photo.png"
        self.state({})
        self.assertIn("--ref-dir", self.call("resume", "estudio01").stderr)

    def test_file_plan(self):
        self.assertEqual(self.call("plan", "--file", "examples/giz.json").returncode, 0)

    def test_plan(self):
        self.assertEqual(
            json.loads(self.call("plan").stdout),
            {"name": "estudio01", "requests": 2, "seconds": 4, "send": False},
        )

    def test_main_chat_blocked(self):
        with self.assertRaises(ValueError):
            Web().open("/")

    def test_invalid(self):
        a, b = self.s["shots"]
        for shots in [
            [a, a],
            [b, a],
            [dict(a, id="../x")],
            [a, dict(b, seconds=31)],
            [dict(a, ref="x")],
            [],
            [a, dict(b, seconds=True)],
        ]:
            with self.subTest(shots=shots), self.assertRaises(ValueError):
                validate(dict(self.s, shots=shots))

    def test_uncertain(self):
        self.state({"foto": {"status": "incerto"}})
        r = self.call("resume", "estudio01")
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("incerto", r.stderr)

    def test_immutable(self):
        self.state({})
        self.s["shots"][0]["prompt"] = "Outro"
        self.assertIn("diferente", self.call("batch").stderr)

    def test_fetch_never_submits(self):
        self.state({})
        r = self.call("fetch", "estudio01")
        self.assertEqual(
            [s["status"] for s in json.loads(r.stdout)["shots"]],
            ["pendente", "pendente"],
        )

    def test_idempotent(self):
        items = {}
        for s in self.s["shots"]:
            p = self.folder / s["id"]
            p.write_bytes(b"local fixture")
            items[s["id"]] = {
                "file": p.name,
                "status": "validado",
                "meta": {"sha256": hashlib.sha256(p.read_bytes()).hexdigest()},
            }
        self.state(items)
        r = self.call("batch")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(r.stdout, self.call("status", "estudio01").stdout)

    def test_local_trim(self):
        p = self.folder / "clipe.mp4"
        subprocess.run(
            [
                "ffmpeg",
                "-v",
                "error",
                "-f",
                "lavfi",
                "-i",
                "color=black:s=576x1024:r=5:d=5",
                "-f",
                "lavfi",
                "-i",
                "anullsrc=d=5",
                "-c:v",
                "libx264",
                "-c:a",
                "aac",
                str(p),
            ],
            check=True,
        )
        x: dict = {"items": {"clipe": {"file": p.name, "start": 0}}}
        check(self.s["shots"][1], self.folder / "state.json", x)
        row = x["items"]["clipe"]
        self.assertEqual(row["status"], "validado")
        self.assertAlmostEqual(
            float(row["cut_meta"]["format"]["duration"]), 4, places=1
        )
        self.assertTrue(p.is_file())
