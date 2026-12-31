"""Exercise the suite from disposable source and install directories."""
import importlib.util
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

KIT = Path(__file__).resolve().parents[1]
NAMES = {"stelline"} | {"stelline-" + n for n in
                        "init start memory pause compact bridge audit wrap architect".split()}


def tree(root):
    return {p.relative_to(root): (p.lstat().st_mode, os.readlink(p) if p.is_symlink()
                                 else p.read_bytes() if p.is_file() else None)
            for p in root.rglob("*")}


class Skills(unittest.TestCase):
    def setUp(self):
        space = tempfile.TemporaryDirectory()
        self.addCleanup(space.cleanup)
        self.base = Path(space.name).resolve()
        self.dest = self.base / "My skills 雪"

    def command(self, *args, kit=KIT, code=0):
        result = subprocess.run([sys.executable, "-IB", str(kit / "scripts/skills.py"),
                                 *map(str, args)], cwd=self.base, text=True, encoding="utf-8",
                                capture_output=True, timeout=20)
        self.assertEqual(result.returncode, code, (result.stdout, result.stderr))
        self.assertFalse(result.stderr)
        return json.loads(result.stdout)

    def test_skills_install(self):
        for report in (self.command("list"), self.command("install", self.dest, "--dry-run")):
            self.assertEqual(set(report["skills"]), NAMES)
        self.assertFalse(self.dest.exists())
        self.assertEqual(self.command("install", self.dest)["status"], "installed")
        before = tree(self.dest)
        self.assertEqual(self.command("verify", self.dest)["status"], "verified")
        self.assertEqual(self.command("install", self.dest)["status"], "unchanged")
        self.assertEqual(tree(self.dest), before)
        self.assertEqual({p.name for p in self.dest.iterdir()}, NAMES)
        kit = self.dest / "stelline"
        router = (kit / "SKILL.md").read_text()
        for name in NAMES:
            folder = self.dest / name
            entry = folder / "SKILL.md"
            self.assertEqual(list(folder.rglob("SKILL.md")), [entry])
            text = entry.read_text()
            self.assertTrue(text.startswith(f"---\nname: {name}\ndescription: "))
            self.assertIn("/" + name, text.splitlines()[2])
            self.assertIn("references/protocol.md", text)
            if name != "stelline":
                source = "assets/skills/" + name + ".md"
                self.assertIn(f"]({source})", router)
                self.assertEqual(text, (kit / source).read_text().replace(
                    "../../references/", "../stelline/references/"))
            for link in re.findall(r"\]\(([^)#]+)", text):
                if "://" not in link:
                    path = (folder / link).resolve(strict=True)
                    self.assertIn(kit, path.parents)
        self.assertEqual((kit / "LICENSE").read_bytes(), (KIT / "LICENSE").read_bytes())
        check = subprocess.run([sys.executable, "-IB", str(kit / "scripts/links.py"), str(self.dest)],
                               text=True, capture_output=True, timeout=15)
        self.assertEqual(check.returncode, 0, check.stdout + check.stderr)

    def test_skills_protect(self):
        self.dest.mkdir()
        for other in ("icm-start", "personal"):
            (self.dest / other).mkdir()
            (self.dest / other / "SKILL.md").write_text("Mine")
        before = tree(self.dest)
        for name in ("Stelline-Wrap", "stelline", "stelline-audit"):
            conflict = self.dest / name
            conflict.mkdir()
            (conflict / "SKILL.md").write_text("My customization")
            prior = tree(self.dest)
            self.command("install", self.dest, code=2)
            self.assertEqual(tree(self.dest), prior)
            shutil.rmtree(conflict)
        self.command("install", self.dest)
        after = tree(self.dest)
        self.assertEqual({p: after[p] for p in before}, before)
        (self.dest / "stelline-start/SKILL.md").write_text("Changed locally")
        (self.dest / "stelline/extra.md").write_text("Private file")
        prior = tree(self.dest)
        for args in (("verify",), ("install",), ("install", "--dry-run")):
            self.command(*args, self.dest, code=2)
        self.assertEqual(prior, tree(self.dest))

    def test_skills_interruption(self):
        spec = importlib.util.spec_from_file_location("installer", KIT / "scripts/skills.py")
        installer = importlib.util.module_from_spec(spec)
        with mock.patch.object(sys, "path", sys.path.copy()):
            spec.loader.exec_module(installer)
        files = installer.package()
        self.dest.mkdir()
        (self.dest / "personal.md").write_text("Owner note")
        original = tree(self.dest)
        with mock.patch.object(installer, "present", side_effect=OSError("Interrupted")):
            with self.assertRaises(OSError):
                installer.install(self.dest, files)
        self.assertEqual(tree(self.dest), original)

        def intervene(dest, files):
            (dest / "stelline-start/SKILL.md").write_text("New work")
            raise OSError("Interrupted")

        with mock.patch.object(installer, "present", side_effect=intervene):
            with self.assertRaises(OSError):
                installer.install(self.dest, files)
        self.assertEqual((self.dest / "stelline-start/SKILL.md").read_text(), "New work")
        self.assertEqual((self.dest / "personal.md").read_text(), "Owner note")

    def test_skills_isolated(self):
        self.command("install", self.dest)
        kit = self.dest / "stelline"
        other = self.base / "Copy"
        for key in ("HANDOFF.md", ".env", "scripts/private.py", "references/extra.md",
                    "assets/skills/rogue.md", ".triad/hidden.md", "evals/extra.md"):
            (kit / key).parent.mkdir(exist_ok=True)
            (kit / key).write_text("Private")
        self.command("install", other, kit=kit)
        self.command("verify", other)
        self.assertFalse(any(b == b"Private" for _, b in tree(other).values()))
        self.command("install", kit / "nested", kit=kit, code=2)
        self.assertFalse((kit / "nested").exists())
        card = kit / "assets/skills/stelline-audit.md"
        card.unlink()
        card.symlink_to(kit / "HANDOFF.md")
        denied = self.base / "denied"
        self.command("install", denied, kit=kit, code=2)
        self.assertFalse(denied.exists())

    def test_skills_links(self):
        actual = self.base / "real"
        actual.mkdir()
        self.dest.symlink_to(actual, target_is_directory=True)
        for path in (self.dest, self.dest / "skills", Path.home(), KIT):
            self.command("install", path, "--dry-run", code=2)
        self.dest.unlink()
        self.dest.mkdir()
        (self.dest / "stelline-wrap").symlink_to(actual)
        before = tree(self.base)
        self.command("install", self.dest, code=2)
        self.assertEqual(tree(self.base), before)

    def test_skills_portable(self):
        self.command("install", self.dest)
        moved = self.base / "Moved kit"
        self.dest.rename(moved)
        self.command("verify", moved)
        kit = moved / "stelline"
        project = self.base / "Tern exhibit"
        project.mkdir()

        def run(*args):
            result = subprocess.run([str(kit / "stelline"), *map(str, args)], cwd=project,
                                    text=True, capture_output=True, timeout=15)
            self.assertEqual(result.returncode, 0, result.stderr + result.stdout)
            return json.loads(result.stdout)

        self.assertEqual(set(run("skills", "list")["skills"]), NAMES)
        # Verify against the trusted source, never the installed kit against itself.
        self.command("verify", moved, kit=kit, code=2)
        self.assertFalse(run("bridge", "inspect", project)["owners"])
        run("init", project)
        self.assertEqual(len(list(project.iterdir())), 2)
        (project / "draft.md").write_text("Nesting pairs.")
        rev = run("handoff", project, "--file", "draft.md")["revision"]
        run("handoff", project, "--auto", "--expect", rev, "--goal", "Check",
            "--progress", "Unit fixed", "--next", "Review", "--file", "draft.md",
            "--retain", "Constraint [hold]: Do not print.")
        before = tree(project)
        self.assertEqual(run("pack", project)["status"], "paused")
        self.assertEqual(run("audit", project)["active"], {"hold": "Constraint"})
        preview = run("compact", "preview", project, "--essentials")
        self.assertIn("Do not print.", preview["summary"])
        self.assertEqual(tree(project), before)
