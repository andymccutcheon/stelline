#!/usr/bin/env python3
"""Black-box checks for the Stelline kit, using only disposable copies."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import importlib.util
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

KIT = Path(__file__).resolve().parents[1]
CORE = KIT / "scripts/stelline.py"
FIXTURES = KIT / "evals/fixtures"


def invoke(script, *args):
    return subprocess.run([sys.executable, "-IB", str(script), *map(str, args)],
                          text=True, capture_output=True, timeout=15, encoding="utf-8")


def tree(root):
    return {p.relative_to(root).as_posix(): p.read_bytes()
            for p in root.rglob("*") if p.is_file()}


class Portable(unittest.TestCase):
    fixtures = FIXTURES

    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.base = Path(temp.name)
        self.root = self.base / "My project"
        self.root.mkdir()

    def cli(self, verb, *args, code=0):
        result = invoke(CORE, verb, self.root, *args)
        self.assertEqual(result.returncode, code, result.stdout + result.stderr)
        self.assertFalse(result.stderr)
        return json.loads(result.stdout)

    def test_init(self):
        self.cli("init")
        starter = tree(self.root)
        self.assertEqual(set(starter), {"AGENTS.md", "STELLINE-HANDOFF.md"})
        self.assertIn(b"STELLINE-HANDOFF.md", starter["AGENTS.md"])
        self.assertNotIn(str(self.root).encode(), b"".join(starter.values()))
        self.cli("init")
        self.assertEqual(tree(self.root), starter)
        self.root = self.base / "copy"
        self.root.mkdir()
        self.cli("init")
        self.assertEqual(tree(self.root), starter)

    def test_stelline_compatibility(self):
        legacy = KIT / "scripts/icm.py"
        old = "ICM-HANDOFF.md"
        new = "STELLINE-HANDOFF.md"
        # Old automation retains its default. Both commands respect a saved route.
        result = invoke(legacy, "init", self.root)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(json.loads(result.stdout)["home"], old)
        prior = tree(self.root)
        self.assertEqual(self.cli("init"), {"home": old, "created": False})
        self.assertEqual(tree(self.root), prior)
        checkpoint = self.cli("handoff", "--expect", self.cli("handoff")["revision"],
                              "--goal", "Check label", "--progress", "Draft", "--next", "Review")
        self.assertEqual(json.loads(invoke(legacy, "handoff", self.root).stdout), checkpoint)
        self.assertEqual(set(tree(self.root)), {"AGENTS.md", old})

        # A lost route must not silently create a second checkpoint.
        (self.root / "AGENTS.md").unlink()
        before = tree(self.root)
        self.cli("init", code=2)
        self.assertEqual(tree(self.root), before)
        self.cli("init", "--adopt", old)
        self.assertEqual(self.cli("handoff")["status"], "paused")

        self.root = self.base / "New project"
        self.root.mkdir()
        self.cli("init")
        before = tree(self.root)
        self.assertEqual(json.loads(invoke(legacy, "init", self.root).stdout),
                         {"home": new, "created": False})
        self.assertEqual(tree(self.root), before)
        (self.root / "AGENTS.md").unlink()
        self.assertEqual(invoke(legacy, "init", self.root).returncode, 2)
        self.assertEqual(set(tree(self.root)), {new})

    def test_conflict(self):
        (self.root / "AGENTS.md").write_bytes(b"# Own rules\r\n")
        home = self.root / "HANDOFF.md"
        home.write_text("User's record.\n")
        before = tree(self.root)
        self.cli("init", code=2)
        self.assertEqual(tree(self.root), before)
        self.cli("init", "--adopt", "HANDOFF.md")
        self.assertTrue((self.root / "AGENTS.md").read_bytes().startswith(before["AGENTS.md"]))
        self.assertTrue(home.read_bytes().startswith(before["HANDOFF.md"]))
        self.assertEqual(set(tree(self.root)), set(before))

    def test_move(self):
        self.cli("init")
        rev = self.cli("handoff")["revision"]
        work = self.root / "draft.md"
        work.write_text("Version one")
        args = ["--expect", rev, "--goal", "Print labels", "--progress", "Proof read",
                "--next", "Send to reviewer", "--file", "draft.md"]
        self.cli("handoff", *args)
        self.cli("handoff", *args, code=2)
        saved = tree(self.root)
        self.assertIn(b"Print labels", saved["STELLINE-HANDOFF.md"])
        self.root = shutil.copytree(self.root, self.base / "unrelated name")
        self.assertEqual(self.cli("handoff")["status"], "paused")
        self.assertEqual(self.cli("pack")["files"], ["AGENTS.md", "STELLINE-HANDOFF.md", "draft.md"])
        (self.root / "draft.md").write_text("Version two")
        self.assertEqual(self.cli("handoff")["changed"], ["draft.md"])
        self.assertEqual(tree(self.root)["STELLINE-HANDOFF.md"], saved["STELLINE-HANDOFF.md"])
        self.root = self.base / "reused"
        self.root.mkdir()
        self.cli("init")
        self.assertNotIn(b"Print labels", b"".join(tree(self.root).values()))

    def test_museum(self):
        shutil.copytree(self.fixtures / "museum", self.root, dirs_exist_ok=True)
        self.cli("init")
        label, sheet, audio = "01_label", "02_print", "audio"
        packet = self.cli("pack", label)
        self.assertEqual(packet["files"], ["AGENTS.md", "STELLINE-HANDOFF.md",
                                          "01_label/CONTEXT.md", "claims/count.md"])
        blocked = self.cli("check", sheet, code=1)
        self.assertEqual(blocked["status"], "blocked")
        for stage in [label, sheet, audio]:
            self.approve(stage)
        (self.root / "claims/count.md").write_text("Erratum: 34,800 nesting pairs.\n")
        self.assertEqual(self.cli("check", label, code=1)["status"], "stale")
        self.assertEqual(self.cli("check", sheet, code=1)["status"], "blocked")
        self.assertEqual(self.cli("check", audio)["status"], "current")
        (self.root / label / "output/label.md").write_text("34,800 nesting pairs\n")
        self.approve(label)
        self.assertEqual(self.cli("check", sheet, code=1)["status"], "stale")

    def approve(self, stage):
        revision = self.cli("check", stage, code=1)["revision"]
        approved = self.cli("check", stage, "--expect", revision, "--record", "pass",
                            "--by", "Curator: checked the proof")
        self.assertEqual(approved["status"], "current")

    def test_quotes(self):
        raw = self.root / "sources/raw"
        raw.mkdir(parents=True)
        (raw / "s1.txt").write_text("今日は晴れです。 cafe\u0301 costs −5.2. Design smart systems.")
        for quote, expected in [("今日は晴れです", 0), ("全く別の嘘の引用", 1), ("...", 1),
                                ("café", 0), ("art", 1), ("5.2", 1), ("-5.2", 0)]:
            with self.subTest(quote=quote):
                (self.root / "note.md").write_text(f'"{quote}" (s1)\n')
                run = invoke(KIT / "scripts/quotes.py", self.root)
                self.assertEqual(run.returncode, expected, run.stdout + run.stderr)

    def test_links(self):
        node = self.root / "process.md"
        for decl in ('consumes: ["one.md", "two.md"] # ignore.md',
                     "produces:\n  - one.md\n  - two.md",
                     "consumes: # inputs\n  - 'one.md'\n  # other.md\n  - two.md"):
            with self.subTest(decl=decl):
                node.write_text("---\n" + decl + "\n---\n")
                run = invoke(KIT / "scripts/links.py", self.root)
                self.assertEqual(run.returncode, 1, run.stdout + run.stderr)
                self.assertIn("one.md", run.stdout)
                self.assertIn("two.md", run.stdout)
                self.assertIn("2 broken", run.stdout)
        node.write_text("## Inputs\n- Working (this run): `later.md` (see reference doc)\n"
                        "- Reference (every run): `now.md`\n")
        run = invoke(KIT / "scripts/links.py", self.root)
        self.assertIn("now.md", run.stdout)
        self.assertNotIn("later.md", run.stdout)

        node.write_text("# ![Project](missing-banner.jpg)\n")
        run = invoke(KIT / "scripts/links.py", self.root)
        self.assertEqual(run.returncode, 1, run.stdout + run.stderr)
        self.assertIn("missing-banner.jpg", run.stdout)

    def test_workspace_map(self):
        (self.root / "Field notes.md").write_text("# Tern survey\n\n[Count](count.md)\n")
        (self.root / "count.md").write_text("# Count\n\n17 nesting pairs.\n")
        graph = self.base / "graph.jsonl"
        page = self.base / "map.html"
        for tool, args in (("index", [self.root]), ("links", [self.root, "--graph", graph]),
                           ("viz", [graph, "-o", page])):
            run = invoke(KIT / f"scripts/{tool}.py", *args)
            self.assertEqual(run.returncode, 0, run.stdout + run.stderr)
        self.assertIn("[Tern survey](Field%20notes.md)", (self.root / "_index.md").read_text())
        self.assertIn({"edge": ["Field notes.md", "count.md"]},
                      [json.loads(line) for line in graph.read_text().splitlines()])
        self.assertIn("17 nesting pairs.", page.read_text(encoding="utf-8"))

    def test_dirty_code(self):
        shutil.copytree(self.fixtures / "museum", self.root, dirs_exist_ok=True)
        source = self.root / "billing.py"
        source.write_text("places = 2\n")
        stage = self.root / "01_label"
        spec = stage / "CONTEXT.md"
        spec.write_text(spec.read_text().replace("claims/count.md", "billing.py"))
        verdict = stage / "output/check.md"
        verdict.write_text("pass\n")
        self.assertEqual(self.cli("check", "01_label", code=1)["status"], "unverified")
        verdict.unlink()
        self.approve("01_label")
        old = self.cli("check", "01_label")
        source.write_text("places = 3\n")
        self.assertEqual(self.cli("check", "01_label", code=1)["status"], "stale")
        self.cli("check", "01_label", "--record", "pass", "--expect", old["revision"],
                 "--by", "Old review", code=2)
        source.unlink()
        self.assertEqual(self.cli("check", "01_label", code=1)["status"], "missing")

    def test_completed_stage(self):
        shutil.copytree(self.fixtures / "museum", self.root, dirs_exist_ok=True)
        self.cli("init")
        self.approve("01_label")
        self.approve("02_print")
        self.cli("handoff", "--goal", "Print", "--progress", "Printed", "--next", "Archive",
                 "--expect", self.cli("handoff", "--file", "02_print/output/sheet.md")["revision"],
                 "--by", "Editor",
                 "--finish", "--file", "02_print/output/sheet.md")
        self.assertEqual(self.cli("handoff")["status"], "finished")
        (self.root / "claims/count.md").write_text("34,800 pairs\n")
        self.assertEqual(self.cli("handoff")["status"], "stale")

    def test_competing(self):
        self.cli("init")
        rev = self.cli("handoff")["revision"]
        def save(i):
            return invoke(CORE, "handoff", self.root, "--expect", rev, "--goal", f"Writer {i}",
                          "--next", "Continue", "--progress", "In progress")
        with ThreadPoolExecutor(max_workers=5) as pool:
            runs = list(pool.map(save, range(5)))
        self.assertEqual(sorted(r.returncode for r in runs), [0, 2, 2, 2, 2])
        winner = next(i for i, r in enumerate(runs) if r.returncode == 0)
        self.assertIn(f"Writer {winner}", (self.root / "STELLINE-HANDOFF.md").read_text())

    def interrupt(self, verb, *args):
        # Interrupt just before the final atomic rename in an independent process.
        fault = ("import os,runpy,sys; os.replace=lambda *a: os._exit(72); "
                 "sys.argv=sys.argv[1:]; runpy.run_path(sys.argv[0],run_name='__main__')")
        run = subprocess.run([sys.executable, "-IB", "-c", fault, str(CORE), verb,
                              str(self.root), *args], timeout=10)
        self.assertEqual(run.returncode, 72)

    def test_interrupted(self):
        self.cli("init")
        rev = self.cli("handoff")["revision"]
        before = tree(self.root)
        self.interrupt("handoff", "--expect", rev, "--goal", "Example",
                       "--progress", "Draft", "--next", "Read")
        for name, original in before.items():
            self.assertEqual((self.root / name).read_bytes(), original)
        self.assertEqual(self.cli("handoff")["revision"], rev)
        self.assertTrue(self.cli("handoff")["drafts"])

    def test_boundaries(self):
        outside = self.base / "outside.md"
        outside.write_text("Do not touch")
        (self.root / "AGENTS.md").symlink_to(outside)
        self.cli("init", code=2)
        self.assertEqual(outside.read_text(), "Do not touch")
        (self.root / "AGENTS.md").unlink()
        (self.root / "agents.md").write_text("Manual instructions")
        self.cli("init", code=2)
        (self.root / "agents.md").unlink()
        self.cli("init")
        rev = self.cli("handoff")["revision"]
        for path in ["../outside.md", ".env", "credentials.json", "STELLINE-HANDOFF.md"]:
            self.cli("handoff", "--goal", "Save", "--progress", "Draft", "--next", "Read",
                     "--file", path, "--expect", rev, code=2)
        self.assertEqual(self.cli("handoff")["revision"], rev)

    def test_manual(self):
        self.cli("init")
        for name, kind in [("AGENTS.md", "entry"), ("STELLINE-HANDOFF.md", "handoff")]:
            template = KIT / f"assets/templates/continuity-{kind}.md"
            self.assertEqual((self.root / name).read_bytes(), template.read_bytes())
        path = self.root / "STELLINE-HANDOFF.md"
        path.write_text("Keep preface\n" + path.read_text().replace("No task saved yet.", "Manual edit")
                        + "Keep postscript\n")
        report = self.cli("handoff")
        self.assertEqual(report["status"], "unverified")
        self.cli("handoff", "--expect", report["revision"], "--goal", "Read",
                 "--progress", "Started", "--next", "Finish", "--blocker", "Owner decision")
        self.assertTrue(path.read_text().startswith("Keep preface\n"))
        self.assertTrue(path.read_text().endswith("Keep postscript\n"))
        self.assertEqual(self.cli("handoff")["status"], "blocked")

    def test_retain_checkpoint(self):
        # The one-file helper must work outside the kit and preserve surrounding prose.
        tool = self.base / "stelline.py"
        shutil.copyfile(CORE, tool)
        home = self.root / "notes.md"
        home.write_text("Owner's preface.\n")
        self.cli("init", "--adopt", home.name)
        (self.root / "draft.md").write_text("3.25%")
        base = self.cli("handoff")["revision"]
        args = ["handoff", self.root, "--goal", "Review rate", "--progress", "Draft ready",
                "--next", "Ask owner", "--file", "draft.md"]
        rule = "Constraint [send]: Do not send the proof."
        result = invoke(tool, *args, "--expect", base, "--retain", rule,
                        "--retain", "Decision [rate]: Use two decimals to match terms.")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        saved = home.read_text()
        self.assertTrue(saved.startswith("Owner's preface.\n"))
        self.assertIn("<!-- /icm-checkpoint -->\n\n<!-- icm-retain -->\n- " + rule, saved)
        self.assertIn("- Decision [rate]: Use two decimals to match terms.\n<!-- /icm-retain -->", saved)
        before = tree(self.root)
        self.assertEqual(invoke(tool, *args, "--expect", base, "--retain",
                                "Question [late]: Ready?").returncode, 2)
        self.assertEqual(tree(self.root), before)
        self.assertEqual(self.cli("handoff"), json.loads(result.stdout))
        again = invoke(tool, *args, "--expect", json.loads(result.stdout)["revision"])
        self.assertEqual(again.returncode, 0, again.stderr)
        self.assertEqual(tree(self.root), before)

    def test_retain_refusal(self):
        self.cli("init")
        home = self.root / "STELLINE-HANDOFF.md"
        old = "<!-- icm-retain -->\n- Decision [a]: Keep the original.\n<!-- /icm-retain -->\n"
        original = old + home.read_text() + "Keep my postscript.\n"
        home.write_text(original)
        fields = ["--goal", "Update", "--progress", "Waiting", "--next", "Ask first"]
        fact = "Decision [b]: Use the corrected proof."
        rev = self.cli("handoff")["revision"]
        before = tree(self.root)
        self.cli("handoff", "--retain", fact, code=2)
        for invalid in ("Decision [a]: Reuse ID.", "Supersede [a]: absent", "Supersede [a]: a",
                        "Unknown [c]: Guess.", "Question [q]: Ready?\n- Decision [x]: Yes.",
                        "Context [p]: token=fixture", "Decision [c]: Hidden\u2028# more"):
            error = self.cli("handoff", *fields, "--expect", rev, "--retain", fact,
                             "--retain", invalid, code=2)
            self.assertNotIn("fixture", str(error))
            self.assertEqual(tree(self.root), before)
        for broken in (original.replace("<!-- /icm-retain -->", ""), original + old,
                       original.replace("icm-retain", "icm-retain:v3")):
            home.write_text(broken)
            current = self.cli("handoff")["revision"]
            self.cli("handoff", *fields, "--expect", current, "--retain", fact, code=2)
            self.assertEqual(home.read_text(), broken)
        home.write_text(original)
        draft = self.root / ".icm-draft-pending"
        draft.write_text("Pending changes")
        self.cli("handoff", *fields, "--expect", rev, "--retain", fact, code=2)
        self.assertEqual(home.read_text(), original)
        draft.unlink()
        self.cli("handoff", *fields, "--expect", rev, "--retain", fact,
                 "--retain", "Supersede [a]: b")
        self.assertTrue(home.read_text().startswith(old.replace("<!-- /icm-retain -->",
                        "- " + fact + "\n- Supersede [a]: b\n<!-- /icm-retain -->")))
        self.assertTrue(home.read_text().endswith("Keep my postscript.\n"))

    def test_memory_audit(self):
        self.cli("init")
        self.assertEqual(self.cli("audit", code=1)["status"], "idle")
        path = self.root / "survey.md"
        path.write_text("38,400 pairs.")
        revision = self.cli("handoff", "--file", "survey.md")["revision"]
        self.cli("handoff", "--auto", "--expect", revision, "--goal", "Exhibit",
                 "--progress", "Source checked", "--next", "Review label",
                 "--file", "survey.md", "--blocker", "Approval pending",
                 "--retain", "Decision [old]: Count birds.",
                 "--retain", "Decision [unit]: Use nesting pairs.",
                 "--retain", "Supersede [old]: unit")
        before = tree(self.root)
        result = self.cli("audit")
        self.assertTrue(result["ok"])
        self.assertEqual(result["status"], "blocked")
        self.assertEqual(result["active"], {"unit": "Decision"})
        self.assertEqual(result["superseded"], {"old": "unit"})
        self.assertNotIn("Count birds", str(result))
        self.assertEqual(tree(self.root), before)
        path.write_text("Changed")
        self.assertEqual(self.cli("audit", code=1)["changed"], ["survey.md"])
        path.unlink()
        (self.root / ".icm-draft-paused").write_text("Unresolved draft")
        before = tree(self.root)
        stale = self.cli("audit", code=1)
        self.assertTrue(stale["drafts"])
        self.assertEqual(stale["missing"], ["survey.md"])
        self.assertEqual(tree(self.root), before)
        note = self.root / "STELLINE-HANDOFF.md"
        note.write_text(note.read_text().replace("Decision [unit]", "Decision [old]"))
        before = tree(self.root)
        self.assertIn("Duplicate fact", self.cli("audit", code=2)["error"])
        self.assertEqual(tree(self.root), before)

    def test_memory_default(self):
        self.cli("init")
        self.assertEqual(self.cli("pack")["memory"], "automatic")
        started = self.cli("handoff")
        self.assertEqual(started["memory"], "automatic")
        entry = self.root / "AGENTS.md"
        self.assertIn("Stelline memory: automatic\n", entry.read_text())
        (self.root / "draft.md").write_text("Local proof.")
        args = ["--goal", "Prepare proof", "--progress", "Draft ready",
                "--next", "Review locally", "--file", "draft.md"]
        updated = self.cli("handoff", "--auto", "--expect", started["revision"], *args,
                           "--retain", "Constraint [proof]: Do not send this proof.")
        self.assertEqual(updated["status"], "paused")
        self.assertEqual(set(tree(self.root)), {"AGENTS.md", "STELLINE-HANDOFF.md", "draft.md"})
        before = tree(self.root)
        self.cli("handoff", "--auto", "--expect", started["revision"], *args, code=2)
        self.cli("handoff", "--auto", code=2)
        selected = self.cli("handoff", "--file", "draft.md")["revision"]
        self.cli("handoff", "--auto", "--expect", selected, *args, "--by", "Self",
                 "--finish", code=2)
        self.assertEqual(tree(self.root), before)

    def test_memory_manual(self):
        self.cli("init", "--memory", "manual")
        entry = self.root / "AGENTS.md"
        handoff = self.root / "STELLINE-HANDOFF.md"
        self.assertIn("Stelline memory: manual\n", entry.read_text())
        current = self.cli("handoff")
        self.assertEqual(current["memory"], "manual")
        args = ["--goal", "Review", "--progress", "Draft", "--next", "Compare"]
        before = tree(self.root)
        self.cli("init")
        self.cli("init", "--memory", "automatic", code=2)
        self.cli("handoff", "--auto", "--expect", current["revision"], *args, code=2)
        self.assertEqual(tree(self.root), before)
        # An explicit update remains available in manual mode.
        self.cli("handoff", "--expect", current["revision"], *args,
                 "--retain", "Decision [unit]: Record nesting pairs.")
        entry.write_text(entry.read_text().replace("memory: manual", "memory: automatic"))
        rev = self.cli("handoff")["revision"]
        self.cli("handoff", "--auto", "--expect", rev, *args,
                 "--retain", "Constraint [send]: Do not print.")
        self.assertIn("Record nesting pairs.", handoff.read_text())
        self.assertIn("Do not print.", handoff.read_text())

    def test_memory_respects_edits(self):
        self.cli("init")
        entry = self.root / "AGENTS.md"
        original = entry.read_text()
        policy = "Stelline memory: automatic\n"
        args = ["--auto", "--goal", "Check", "--progress", "Draft", "--next", "Read"]
        for content, mode in ((original.replace(policy, ""), "existing"),
                              (original + "Stelline memory: manual\n", "review"),
                              (original.replace(policy, "Stelline memory: unknown\n"), "review")):
            entry.write_text(content)
            info = self.cli("handoff")
            self.assertEqual(info["memory"], mode)
            before = tree(self.root)
            self.cli("handoff", *args, "--expect", info["revision"], code=2)
            self.assertEqual(tree(self.root), before)
        entry.write_text(original)
        home = self.root / "STELLINE-HANDOFF.md"
        home.write_text(home.read_text().replace("No task saved yet.", "Owner correction."))
        info = self.cli("handoff")
        before = tree(self.root)
        self.cli("handoff", *args, "--expect", info["revision"], code=2)
        self.assertEqual(tree(self.root), before)

    def test_memory_safety(self):
        self.cli("init")
        rev = self.cli("handoff")["revision"]
        fields = ["--auto", "--expect", rev, "--goal", "Check", "--next", "Review"]
        before = tree(self.root)
        err = self.cli("handoff", *fields, "--progress", "token=fixture", code=2)
        self.assertNotIn("fixture", str(err))
        self.assertEqual(tree(self.root), before)
        (self.root / ".icm-draft-interrupted").write_text("Unfinished owner edit")
        before = tree(self.root)
        self.cli("handoff", *fields, "--progress", "Checked", code=2)
        self.assertEqual(tree(self.root), before)

    def test_proactive_route(self):
        # Existing projects own their instructions, even if their route predates this kit.
        self.cli("init")
        entry = self.root / "AGENTS.md"
        guidance = entry.read_text()
        self.assertIn("before context gets crowded", guidance)
        self.assertIn("permission", guidance)
        self.assertIn("read-only", guidance)
        self.assertIn("Supersede", guidance)
        self.assertIn("next safe action", guidance)
        self.assertLessEqual(len(guidance.split()), 160)
        entry.write_text("Keep the owner's rules.\n" + guidance.splitlines()[0] + "\nContinue manually.\n")
        before = tree(self.root)
        self.assertFalse(self.cli("init")["created"])
        self.assertEqual(tree(self.root), before)

    def test_preserve_review(self):
        shutil.copytree(self.fixtures / "museum", self.root, dirs_exist_ok=True)
        self.approve("audio")
        note = self.root / "audio/output/check.md"
        note.write_text(note.read_text() + "Curator's correction\n")
        before = note.read_bytes()
        state = self.cli("check", "audio", code=1)
        self.cli("check", "audio", "--expect", state["revision"], "--record", "pass",
                 "--by", "Recorded", code=2)
        self.assertEqual(note.read_bytes(), before)

    def test_first_review(self):
        self.cli("init")
        draft = self.root / "draft.md"
        draft.write_text("version reviewed")
        save = ["--goal", "Approve draft", "--progress", "Proof read",
                "--next", "Archive", "--by", "Editor", "--finish", "--file", "draft.md"]
        old = self.cli("handoff", "--file", "draft.md")
        draft.write_text("edited after review")
        before = tree(self.root)
        self.cli("handoff", *save, "--expect", old["revision"], code=2)
        self.assertEqual(tree(self.root), before)
        new = self.cli("handoff", "--file", "draft.md")
        self.cli("handoff", *save, "--expect", new["revision"])
        draft.unlink()
        self.assertEqual(self.cli("handoff")["status"], "stale")

    def test_permission(self):
        self.cli("init")
        fields = ["--goal", "Invoice", "--progress", "Totals checked", "--next", "Ask client"]
        self.cli("handoff", *fields, "--blocker", "Client must approve",
                 "--expect", self.cli("handoff")["revision"])
        before = tree(self.root)
        rev = self.cli("handoff")["revision"]
        self.cli("handoff", *fields, "--expect", rev, code=2)
        self.assertEqual(tree(self.root), before)
        (self.root / "permission.md").write_text("Client approved.")
        study = self.cli("handoff", "--file", "permission.md")
        save = [*fields, "--by", "Client", "--finish", "--file", "permission.md",
                "--expect", study["revision"]]
        self.cli("handoff", *save, code=2)
        self.assertEqual(self.cli("handoff", *save, "--resolved", "Client approved")["status"],
                         "finished")

    def test_init_preflight(self):
        entry = self.root / "AGENTS.md"
        entry.write_bytes(b"x" * (4 * 1024 * 1024 - 12))
        self.cli("init", code=2)
        self.assertEqual(set(tree(self.root)), {"AGENTS.md"})
        entry.write_text("Continue at [our handoff](notes/HANDOFF.md).\n")
        (self.root / "notes").mkdir()
        (self.root / "notes/HANDOFF.md").write_text("Approved home.")
        before = tree(self.root)
        self.cli("init", code=2)
        self.cli("init", "--adopt", "absent/../notes/HANDOFF.md", code=2)
        self.assertEqual(tree(self.root), before)
        self.cli("init", "--adopt", "notes/HANDOFF.md")
        self.assertEqual(self.cli("handoff")["home"], "notes/HANDOFF.md")

    def test_cite_review(self):
        shutil.copytree(self.fixtures / "museum", self.root, dirs_exist_ok=True)
        self.cli("init")
        self.approve("audio")
        name = "audio/output/check.md"
        current = self.cli("handoff", "--file", name)
        self.cli("handoff", "--expect", current["revision"], "--file", name, "--by", "Editor",
                 "--goal", "Narration", "--progress", "Approved", "--next", "Archive", "--finish")
        (self.root / "sources/interview.txt").write_text("Correction.")
        self.assertEqual(self.cli("handoff")["status"], "stale")

    def test_manual_refs(self):
        self.cli("init")
        home = self.root / "STELLINE-HANDOFF.md"
        home.write_text(home.read_text().replace("- State: idle",
                                                "- State: paused\n- Evidence: `source.md`"))
        manual = self.cli("pack")
        self.assertEqual(manual["status"], "unverified")
        self.assertEqual(manual["files"], ["AGENTS.md", "STELLINE-HANDOFF.md", "source.md"])


    def test_edit_pause(self):
        self.cli("init")
        folder = self.root / "output"
        folder.mkdir()
        draft = folder / "report.md"
        draft.write_text("One")
        fields = ["--goal", "Publish", "--progress", "Edited", "--next", "Proof",
                  "--file", "output/report.md"]
        pause = self.cli("handoff", *fields, "--expect", self.cli("handoff")["revision"])
        self.assertEqual(pause["status"], "paused")
        draft.write_text("Two")
        self.assertEqual(self.cli("handoff")["status"], "stale")
        self.assertEqual(self.cli("handoff", *fields, "--expect", pause["revision"])["status"],
                         "paused")
        rev = self.cli("handoff", "--file", "output/report.md")["revision"]
        finish = self.cli("handoff", *fields, "--expect", rev, "--finish", "--by", "Editor")
        self.assertEqual(finish["status"], "finished")
        os.link(draft, self.base / "backup")
        self.assertEqual(self.cli("handoff")["changed"], ["output/report.md"])
        self.cli("handoff", "--expect", finish["revision"], *fields, code=2)
        self.cli("handoff", "--expect", finish["revision"], "--goal", "Review",
                 "--progress", "Blocked", "--next", "Inspect backup")

    def test_review_draft(self):
        shutil.copytree(self.fixtures / "museum", self.root, dirs_exist_ok=True)
        out = self.root / "audio/output"
        rev = self.cli("check", "audio", code=1)["revision"]
        self.interrupt("check", "audio", "--record", "pass", "--by", "Listener", "--expect", rev)
        self.assertTrue(self.cli("check", "audio", code=1)["drafts"])
        self.assertFalse((out / "check.md").exists())
        product = out / "intro.md"
        product.write_bytes(b"")
        empty = self.cli("check", "audio", code=1)
        self.assertEqual(empty["empty"], ["audio/output/intro.md"])
        self.assertEqual(empty["missing"], [])
        self.cli("check", "audio", "--record", "pass", "--by", "Reader",
                 "--expect", empty["revision"], code=2)
        product.unlink()
        missing = self.cli("check", "audio", code=1)
        self.assertNotEqual(missing["revision"], empty["revision"])
        self.cli("check", "audio", "--record", "fail", "--by", "Missing proof",
                 "--expect", missing["revision"], code=1)
        self.assertIn("Missing proof", (out / "check.md").read_text())
        product.write_text("Terns nest on the breakwater.\n")
        self.approve("audio")

    def test_modes_and_routes(self):
        prior = os.umask(0o027)
        try:
            self.cli("init")
            shutil.copytree(self.fixtures / "museum", self.root, dirs_exist_ok=True)
            self.approve("audio")
            for name in ["AGENTS.md", "STELLINE-HANDOFF.md", "audio/output/check.md"]:
                self.assertEqual((self.root / name).stat().st_mode & 0o777, 0o640)
        finally:
            os.umask(prior)
        self.root = self.base / "other"
        self.root.mkdir()
        note = self.root / "HANDOFF.md"
        note.write_text("Prior instructions")
        note.chmod(0o600)
        self.cli("init", "--adopt", "./HANDOFF.md")
        before = tree(self.root)
        self.cli("init", "--adopt", "HANDOFF.md")
        self.assertEqual(note.stat().st_mode & 0o777, 0o600)
        self.assertEqual(tree(self.root), before)

    def test_quote_edges(self):
        raw = self.root / "sources/raw"
        raw.mkdir(parents=True)
        (raw / "src.txt").write_text("今日は晴れです。这里是北京。วันนี้อากาศดี。 We can’t wait.")
        for good, bad in [('„晴れです“', '„Falsch“'), ('«北京»', '«上海»'), ('‘อากาศ’', '‘No’'),
                          ('「今日は」', '「昨日」'), ('“We can’t wait”', '“We can wait”'),
                          ('‘We can’t wait’', '‘We can wait’')]:
            for fragment, expected in [(good, 0), (bad, 1)]:
                with self.subTest(fragment=fragment):
                    (self.root / "note.md").write_text(f"{fragment} (src)\n")
                    run = invoke(KIT / "scripts/quotes.py", self.root)
                    self.assertIn("1 quotes checked", run.stdout)
                    self.assertEqual(run.returncode, expected, run.stdout + run.stderr)


    def test_contract_loss(self):
        shutil.copytree(self.fixtures / "museum", self.root, dirs_exist_ok=True)
        self.cli("init")
        self.approve("audio")
        name = "audio/output/intro.md"
        fields = ["--file", name, "--by", "Editor", "--goal", "Review audio",
                  "--progress", "Checked", "--next", "Archive", "--finish"]
        rev = self.cli("handoff", "--file", name)["revision"]
        self.cli("handoff", *fields, "--expect", rev)
        contract = self.root / "audio/CONTEXT.md"
        contract.unlink()
        (self.root / "audio/output/check.md").unlink()
        self.assertEqual(self.cli("handoff")["status"], "stale")
        self.cli("handoff", *fields, "--expect", self.cli("handoff", "--file", name)["revision"],
                 code=2)

    def test_plain_context(self):
        self.cli("init")
        (self.root / "CONTEXT.md").write_text("# Project background\nNot a checked stage.")
        (self.root / "output").mkdir()
        (self.root / "output/final.md").write_text("Reviewed")
        name = "output/final.md"
        rev = self.cli("handoff", "--file", name)["revision"]
        finished = self.cli("handoff", "--file", name, "--by", "Editor", "--expect", rev,
                            "--goal", "Proof", "--progress", "Checked", "--next", "Archive",
                            "--finish")
        self.assertEqual(finished["status"], "finished")


    def test_old_workflow(self):
        shutil.copytree(self.fixtures / "museum", self.root, dirs_exist_ok=True)
        stage = self.root / "audio"
        original = tree(self.root)
        files = self.cli("pack", "audio")["files"]
        self.assertEqual(files, ["audio/CONTEXT.md", "sources/interview.txt"])
        self.assertEqual(tree(self.root), original)
        (stage / "output/check.md").write_text("pass\n")
        contract = stage / "CONTEXT.md"
        contract.write_text(contract.read_text().replace("interview.txt`", "interview.txt` (the brief)"))
        self.cli("init")
        name = "audio/output/intro.md"
        args = ["--goal", "Narration", "--next", "Review", "--progress", "Drafted", "--file", name]
        pause = self.cli("handoff", *args, "--expect", self.cli("handoff")["revision"])
        self.assertEqual((pause["status"], pause["changed"], pause["unchecked"]),
                         ("paused", [], [name]))
        selection = ["--file", "audio/CONTEXT.md", "--file", "sources/interview.txt"]
        reviewed = self.cli("handoff", "--file", name, *selection)
        self.cli("handoff", *args, *selection, "--finish", "--by", "Listener: matched to interview",
                 "--expect", reviewed["revision"])
        self.assertEqual((stage / "output/check.md").read_text(), "pass\n")
        self.assertEqual(self.cli("handoff")["status"], "finished")
        (self.root / "sources/interview.txt").write_text("Changed after review.")
        self.assertEqual(self.cli("handoff")["status"], "stale")

    def test_manual_tag(self):
        self.cli("init")
        (self.root / "draft.md").write_text("Ready")
        note = self.root / "STELLINE-HANDOFF.md"
        note.write_text(note.read_text().replace("- State: idle",
                        "- State: paused\n- Evidence: `draft.md` " + "b" * 64 + " (stage)"))
        self.cli("handoff", "--goal", "G", "--next", "N", "--progress", "P", "--file", "draft.md",
                 "--expect", self.cli("handoff")["revision"])
        self.assertEqual(self.cli("pack")["status"], "paused")
        self.assertNotIn("(stage)", note.read_text())

    def test_owners(self):
        for name in ("CLAUDE.md", "GEMINI.md"):
            entry = self.root / name
            entry.write_text("At pause, update notes/HANDOFF.md.")
            before = tree(self.root)
            self.cli("init", code=2)
            self.assertEqual(tree(self.root), before)
            entry.unlink()
        entry = self.root / "AGENTS.md"
        entry.write_text("Before release, follow the handoff checklist in docs/RELEASE.md.")
        self.cli("init", "--adopt", "STELLINE-HANDOFF.md")
        self.assertEqual(self.cli("handoff")["status"], "idle")

    def test_readonly(self):
        path = self.root / "AGENTS.md"
        path.write_text("Protected instructions")
        path.chmod(0o444)
        before = tree(self.root)
        self.cli("init", code=2)
        self.assertEqual(tree(self.root), before)
        path.chmod(0o644)
        self.cli("init")
        note = self.root / "STELLINE-HANDOFF.md"
        note.chmod(0o444)
        before = tree(self.root)
        self.cli("handoff", "--expect", self.cli("handoff")["revision"], "--goal", "G",
                 "--progress", "P", "--next", "N", code=2)
        self.assertEqual(tree(self.root), before)

    def test_review_text(self):
        shutil.copytree(self.fixtures / "museum", self.root, dirs_exist_ok=True)
        self.approve("audio")
        note = self.root / "audio/output/check.md"
        text = note.read_text()
        self.assertIn("Rule: Compare the words", text)
        self.assertIn("Inputs:\n- `sources/interview.txt`", text)
        self.assertIn("Outputs:\n- `audio/output/intro.md`", text)
        note.write_text(text.replace("Compare", "Ignore"))
        result = self.cli("check", "audio", code=1)
        self.assertEqual(result["status"], "stale")
        self.cli("check", "audio", "--record", "pass", "--by", "R",
                 "--expect", result["revision"], code=2)

    def test_legacy_paths(self):
        (self.root / "notes.md").write_text("Not the requested file")
        (self.root / "_shared").mkdir()
        for line in ["consumes:\n  - old notes.md", "produces: [old notes.md, notes.md]",
                     "consumes: ['two, notes.md', old notes.md] # ignore.md"]:
            (self.root / "job.md").write_text("---\n" + line + "\n---\n## Inputs\n"
                                              "- Shared reference (every run): `_shared/voice.md`\n")
            run = invoke(KIT / "scripts/links.py", self.root)
            self.assertEqual(run.returncode, 1)
            self.assertIn("old notes.md", run.stdout)
            self.assertIn("_shared/voice.md", run.stdout)
            self.assertNotIn("ignore.md", run.stdout)
            if "two," in line:
                self.assertIn("two, notes.md", run.stdout)

    def test_nested_quotes(self):
        raw = self.root / "sources/raw"
        raw.mkdir(parents=True)
        (raw / "src.txt").write_text("彼は『嘘だ』と言った。 Hier il a dit ‹ oui › hier. 今日は晴れです。这里是北京。")
        for text, expected in [("「彼は『本当だ』と言った」", 1), ("「彼は『嘘だ』と言った」", 0),
                               ("«Le ministre a dit ‹ non › hier»", 1),
                               ("«Hier il a dit ‹ oui › hier»", 0), ("「今日は…北京」", 0),
                               ("「今日は…南京」", 1), ("「今…京」", 1)]:
            with self.subTest(text=text):
                (self.root / "quote.md").write_text(f"{text} (src)")
                result = invoke(KIT / "scripts/quotes.py", self.root)
                self.assertIn("1 quotes checked", result.stdout)
                self.assertEqual(result.returncode, expected, result.stdout + result.stderr)

    def test_quote_citations(self):
        raw = self.root / "sources/raw"
        raw.mkdir(parents=True)
        (raw / "src.txt").write_text("This choice will not be made today. Costs −5.2%.")
        for fragment, code in [('"This choice ... be made today" (src)', 1),
                               ('"Costs 5.2%" (src)', 1), ('"Costs −5.2%" (src)', 0),
                               ('"" (src)', 1), ('"Missing source" (gone p. 1)', 1)]:
            with self.subTest(fragment=fragment):
                (self.root / "note.md").write_text(fragment)
                result = invoke(KIT / "scripts/quotes.py", self.root)
                self.assertEqual(result.returncode, code, result.stdout + result.stderr)


    def test_missing_stage_review(self):
        shutil.copytree(self.fixtures / "museum", self.root, dirs_exist_ok=True)
        self.cli("init")
        fields = ["--by", "Editor", "--goal", "Print", "--progress", "Proof",
                  "--next", "Print", "--finish"]
        name = "01_label/output/label.md"
        before = self.cli("handoff", "--file", name)
        self.cli("handoff", *fields, "--file", name, "--expect", before["revision"], code=2)
        self.approve("01_label")
        self.approve("02_print")
        (self.root / "claims/count.md").write_text("Erratum: 34,800 nesting pairs")
        sheet = "02_print/output/sheet.md"
        receipt = self.root / "02_print/output/check.md"
        for bare in (True, False):
            if bare:
                receipt.write_text("pass\n")
            else:
                receipt.unlink()
            self.assertEqual(self.cli("check", "02_print", code=1)["status"], "blocked")
            for selection in [[sheet], [sheet, "02_print/CONTEXT.md", name]]:
                args = [arg for item in selection for arg in ("--file", item)]
                rev = self.cli("handoff", *args)["revision"]
                self.cli("handoff", *fields, *args, "--expect", rev, code=2)
        self.assertEqual(self.cli("handoff")["status"], "idle")

    def test_annotation(self):
        raw = self.root / "sources/raw"
        raw.mkdir(parents=True)
        (raw / "src.txt").write_text("Wir haben das Budget nicht genehmigt. 今日は晴れです。 "
                                    "Vi godkände inte budgeten. The gate.")
        for text, expected in [
            ('»Wir haben das Budget genehmigt« (src)', 1),
            ('»Wir haben das Budget nicht genehmigt« (src)', 0),
            ('”Vi godkände budgeten” (src)', 1), ('”Vi godkände inte budgeten” (src)', 0),
            ('›Falsch‹ (src)', 1), ('「昨日は雨でした」（src）', 1), ('「今日は晴れです」（src）', 0),
            ('Users call it "the gate" (informal).', 0), ('"the gate" (2019)', 0),
            ('"the gate" (sic) (src)', 0), ('"not found" (sic) (src)', 1),
            ('"missing" (other p. 12)', 1), ('## In their words\n- "gone" (other)', 1)
        ]:
            with self.subTest(text=text):
                (self.root / "note.md").write_text(text)
                result = invoke(KIT / "scripts/quotes.py", self.root)
                if "src" in text:
                    self.assertIn("1 quotes checked", result.stdout)
                self.assertEqual(result.returncode, expected, result.stdout + result.stderr)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fixtures", type=Path, default=FIXTURES)
    parser.add_argument("--strict", action="store_true")
    parser.add_argument("--companions", action="store_true",
                        help="Also run Compaction, Bridge and skill installation exercises (including disposable Git)")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    Portable.fixtures = args.fixtures
    tests = unittest.defaultTestLoader.loadTestsFromTestCase(Portable)
    required = set("init stelline_compatibility conflict move museum quotes links workspace_map dirty_code completed_stage "
                   "competing interrupted boundaries manual preserve_review first_review "
                   "permission init_preflight cite_review manual_refs edit_pause "
                   "review_draft modes_and_routes quote_edges contract_loss plain_context "
                   "old_workflow retain_checkpoint memory_safety retain_refusal proactive_route "
                   "memory_default memory_manual memory_respects_edits memory_audit "
                   "manual_tag owners readonly review_text legacy_paths "
                   "nested_quotes quote_citations missing_stage_review annotation".split())
    if args.companions:
        spec = importlib.util.spec_from_file_location("companions", KIT / "evals/companions.py")
        suite = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(suite)
        suite.Companions.fixtures = args.fixtures
        tests.addTests(unittest.defaultTestLoader.loadTestsFromTestCase(suite.Companions))
        required.update("working_topics working_integrity working_legacy working_budget "
                        "working_evidence working_review working_hidden_authority working_scale "
                        "working_coverage working_lookup working_guards working_pages "
                        "working_transitions working_external".split())
        skills_spec = importlib.util.spec_from_file_location("skills_tests", KIT / "evals/skills.py")
        skills = importlib.util.module_from_spec(skills_spec)
        skills_spec.loader.exec_module(skills)
        tests.addTests(unittest.defaultTestLoader.loadTestsFromTestCase(skills.Skills))
        required.update("skills_install skills_protect skills_isolated skills_links skills_portable "
                        "skills_interruption".split())
        required.update("shadow_cycles shadow_prior_and_conflict shadow_budget shadow_change "
                        "shadow_essentials shadow_decision_changes retain_misplaced "
                        "bridge_memory shadow_privacy shadow_markdown shadow_unknown shadow_stage "
                        "bridge_overlay bridge_rehearsal bridge_git bridge_moves bridge_drift "
                        "bridge_undo_conflict bridge_unsafe bridge_interruption compact_after_bridge "
                        "bridge_concurrent bridge_owner_and_manifest bridge_edited_owner "
                        "bridge_undetected_consumer bridge_opt_in_status bridge_unreviewed_files "
                        "bridge_new_owner bridge_recovery_edit bridge_interrupted_exit "
                        "bridge_inverse_inventory bridge_unselected_target "
                        "bridge_parent_access bridge_prejournal_access "
                        "shadow_writer_interleaving bridge_binary_after_move "
                        "bridge_spaced_owner bridge_project_modes bridge_missing_source_parent "
                        "bridge_legacy_owner_spans bridge_interrupted_prune "
                        "bridge_relative_handoff_link bridge_handoff_as_target "
                        "bridge_handwritten_evidence "
                        "bridge_transient_handoff_links bridge_transient_handoff_rehearsal "
                        "bridge_inherited_setgid "
                        "bridge_check_reverted shadow_approval_race stelline_launcher".split())
    present = {case.id().split(".test_")[-1] for case in tests}
    result = unittest.TestResult()
    tests.run(result)
    errors = [f"{case}: {msg}" for case, msg in result.failures + result.errors]
    if result.expectedFailures or result.unexpectedSuccesses:
        errors.append("Expected failures or unexpected successes are not passing tests")
    if args.strict and required - present:
        errors.append("Missing: " + ", ".join(sorted(required - present)))
    if result.skipped or not result.testsRun or result.testsRun != len(present):
        errors.append("Skipped or missing required tests")
    report = dict(ok=not errors, tests=result.testsRun, errors=errors)
    print(json.dumps(report, ensure_ascii=False, indent=None if args.json else 2))
    return int(bool(errors))


if __name__ == "__main__":
    sys.exit(main())
