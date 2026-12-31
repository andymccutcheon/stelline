#!/usr/bin/env python3
"""Offline, public-command acceptance cases for the optional companions."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

KIT = Path(__file__).resolve().parents[1]
SCRIPTS = KIT / "scripts"


def tree(root):
    return {p.relative_to(root).as_posix(): (p.lstat().st_mode,
            os.readlink(p) if p.is_symlink() else p.read_bytes() if p.is_file() else None)
            for p in root.rglob("*")}


class Companions(unittest.TestCase):
    fixtures = KIT / "evals/fixtures"

    def setUp(self):
        space = tempfile.TemporaryDirectory()
        self.addCleanup(space.cleanup)
        self.base = Path(space.name).resolve()
        self.root = self.base / "Project 雪"
        self.root.mkdir()
        self.shadow = self.base / "Resume.md"
        self.side = self.base / "Rehearsal"
        self.draft = self.root / "draft.md"
        self.draft.write_text("# Draft\nThe rate is 3.\n")

    def call(self, tool, verb, *args, code=0):
        result = subprocess.run([sys.executable, "-IB", str(SCRIPTS / (tool + ".py")),
                                 verb, str(self.root), *map(str, args)],
                                text=True, capture_output=True, timeout=15, encoding="utf-8")
        self.assertEqual(result.returncode, code, (verb, result.stdout, result.stderr))
        self.assertFalse(result.stderr)
        return json.loads(result.stdout)

    def core(self, verb, *args, **kw):
        return self.call("stelline", verb, *args, **kw)

    def compact(self, verb, *args, **kw):
        return self.call("compact", verb, self.shadow, *args, **kw)

    def bridge(self, verb, *args, **kw):
        return self.call("bridge", verb, self.side, *args, **kw)

    def pause(self, name="draft.md", *extra):
        rev = self.core("handoff")["revision"]
        return self.core("handoff", "--expect", rev, "--goal", "Check the rate",
                        "--progress", "Updated draft", "--next", "Review the current terms",
                        "--file", name, *extra)

    def test_stelline_launcher(self):
        def launch(*args):
            result = subprocess.run([str(KIT / "stelline"), *map(str, args)], cwd=self.base,
                                    text=True, capture_output=True, timeout=15, encoding="utf-8")
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            return json.loads(result.stdout)

        self.assertEqual(launch("bridge", "inspect", self.root)["owners"], [])
        self.assertEqual(launch("init", self.root)["home"], "STELLINE-HANDOFF.md")
        self.pause()
        before = tree(self.root)
        self.assertEqual(launch("handoff", self.root), self.core("handoff"))
        self.assertEqual(launch("compact", "preview", self.root, self.shadow), self.compact("preview"))
        self.assertEqual(tree(self.root), before)
        self.assertFalse(self.shadow.exists())

    def retain(self):
        self.core("init")
        self.pause("draft.md", "--blocker", "Await approval")
        self.note = self.root / "STELLINE-HANDOFF.md"
        self.note.write_text(self.note.read_text() + "\n<!-- icm-retain -->\n"
                             "- Decision [one]: Owner chose one decimal.\n"
                             "- Constraint [privacy]: Keep “北” local.\n"
                             "- Question [rate]: Is the displayed price approved?\n"
                             "- Failure [last]: Rounding down lost precision.\n"
                             "- Context [noise]: Optional old log.\n"
                             "<!-- /icm-retain -->\n")

    def save(self, *extra):
        preview = self.compact("preview", *extra)
        saved = self.compact("save", "--expect", preview["revision"], *extra)
        self.assertEqual(saved["summary"].encode(), self.shadow.read_bytes())
        self.assertEqual(saved["bytes"], len(self.shadow.read_bytes()))
        self.assertEqual(preview["summary"], saved["summary"])
        return preview

    def focused(self):
        self.core("init")
        facts = ("Constraint [access]: Review only until Friday. No external release.",
                 "Decision [old]: One proof permitted.",
                 "Protect [old]: always", "Decision [spent]: One proof used; no repeats.",
                 "Supersede [old]: spent", "Recall [spent]: printing",
                 "Question [dissent]: The reviewer disagrees; ask the curator.",
                 "Decision [print]: Use two decimals for the press.", "Recall [print]: printing",
                 "Decision [rate]: Use pairs because birds double-count.", "Recall [rate]: display",
                 "Needs [rate]: source,old", "Failure [source]: Use the corrected table.",
                 "Recall [source]: research", "Needs [source]: legend",
                 "Context [legend]: Read column B.", "Needs [legend]: rate",
                 "Context [edit]: User correction: 38,400 pairs.", "Protect [edit]: always",
                 "Context [temp]: Review the layout.")
        self.pause("draft.md", "--auto", "--focus", "display",
                   *(v for f in facts for v in ("--retain", f)))
        return self.root / "STELLINE-HANDOFF.md"

    def test_working_topics(self):
        note = self.focused()
        before = tree(self.base)
        working = self.compact("preview", "--working")
        self.assertEqual(working["topics"], ["display"])
        counts = self.core("audit", "--brief")
        self.assertEqual(counts["topic_count"], 3)
        self.assertEqual(counts["protected_count"], 2)
        self.assertNotIn("active", counts)
        self.assertEqual(working["retained"], ["access", "spent", "dissent", "rate", "source", "legend", "edit"])
        self.assertNotIn("One proof permitted", working["summary"])
        self.assertNotIn("Supersede [", working["summary"])
        self.assertEqual(working["excluded"]["print"], "recall: printing")
        self.assertIn("One proof used; no repeats.", working["summary"])
        self.assertIn("38,400 pairs.", working["summary"])
        self.assertIn("One proof permitted.", note.read_text())
        other = self.compact("preview", "--working", "--scope", "printing")
        self.assertEqual(other["retained"], ["access", "spent", "dissent", "print", "edit"])
        both = self.compact("preview", "--working", "--scope", "printing", "--include", "rate")
        self.assertEqual(set(both["retained"]), set(working["retained"]) | {"print"})
        history = self.call("compact", "history", "--id", "old")
        self.assertEqual(history["effective"], "spent")
        self.assertIn("- Decision [old]: One proof permitted.", history["rows"])
        self.assertIn("- Supersede [old]: spent", history["rows"])
        self.assertNotIn("two decimals", str(history))
        full = self.compact("preview", "--essentials")
        self.assertIn("print", full["retained"])
        self.assertIn("legend", full["retained"])
        self.assertIn("edit", full["retained"])
        for flags in (("--scope", "unknown"), ("--include", "missing"), ("--omit", "edit"),
                      ("--omit", "legend"), ("--evidence", "unverified.md"), ("--essentials",)):
            self.compact("preview", "--working", *flags, code=2)
        self.assertEqual(before, tree(self.base))

    def test_working_integrity(self):
        note = self.focused()
        original = note.read_text()
        for broken in (original.replace("One proof permitted.", "Rewritten history."),
                       original.replace("- Protect [edit]: always\n", ""),
                       original.replace("- Constraint [access]: Review only until Friday. No external release.\n", "")):
            note.write_text(broken)
            self.core("audit", code=2)
            self.call("compact", "preview", "--working", code=2)
            revision = self.core("handoff")["revision"]
            self.core("handoff", "--auto", "--expect", revision, "--goal", "A", "--progress", "B",
                      "--next", "C", "--file", "draft.md", code=2)
            self.assertEqual(note.read_text(), broken)
        note.write_text(original)
        self.save("--working", "--pin", "temp")
        self.assertTrue(self.compact("verify", "--working", "--pin", "temp")["matches"])
        self.assertIn("Repeat --pin", str(self.compact("preview", "--working", code=1)["risks"]))
        self.compact("preview", "--essentials", code=2)
        self.pause("draft.md", "--retain", "Decision [updated]: Corrected the rate.",
                   "--retain", "Supersede [rate]: updated")
        new = self.save("--working", "--omit", "temp")
        self.assertIn("updated", new["retained"])
        self.assertIn("print", new["retained"])  # No focus on this checkpoint.
        self.assertNotIn("rate", new["retained"])

    def test_working_legacy(self):
        self.retain()
        original = self.note.read_text()
        rev = self.core("handoff")["revision"]
        self.assertEqual(self.core("audit", code=1)["retention"], "unsealed")
        baseline = self.compact("preview", "--essentials")
        self.assertTrue(baseline["review"])
        held = self.compact("preview", "--working", code=1)
        self.assertEqual(held["retained"], baseline["retained"])
        self.assertIsNone(self.compact("preview", "--working", "--brief", code=1)["summary"])
        self.core("handoff", "--expect", rev, "--seal", "--auto", code=2)
        self.core("handoff", "--expect", rev, "--seal", "--next", "Changed", code=2)
        self.core("handoff", "--expect", rev, "--auto", "--goal", "A", "--progress", "B",
                  "--next", "C", "--blocker", "Await approval", "--file", "draft.md", code=2)
        self.assertEqual(self.note.read_text(), original)
        self.note.write_text(original.replace("- Constraint [privacy]: Keep “北” local.\n", ""))
        self.core("handoff", "--seal", "--expect", rev, code=2)
        self.assertEqual(self.compact("preview", "--working", code=1)["retention"], "unsealed")
        self.note.write_text(original)
        self.draft.write_text("Different.")
        self.core("handoff", "--seal", "--expect", rev, code=2)
        self.draft.write_text("# Draft\nThe rate is 3.\n")
        self.core("handoff", "--seal", "--expect", rev)
        self.assertEqual(self.core("audit")["retention"], "sealed")
        sealed = self.note.read_text()
        self.assertEqual(sealed.split("- Retention: ")[0], original.split("<!-- icm-snapshot:")[0])
        self.assertEqual(sealed.split("<!-- /icm-checkpoint -->")[1],
                         original.split("<!-- /icm-checkpoint -->")[1])
        self.save("--working")
        previous = self.shadow.read_bytes()
        self.note.write_text(sealed.replace("Optional old log.", "Changed."))
        self.compact("preview", "--working", code=2)
        # A prior shadow still catches a rewrite if an older helper loses the seal.
        self.note.write_text(original.replace("Optional old log.", "Changed."))
        report = self.compact("preview", "--working", code=1)
        self.assertIn("Earlier history", str(report["risks"]))
        self.compact("save", "--working", "--expect", report["revision"], code=2)
        self.assertEqual(self.shadow.read_bytes(), previous)

    def test_working_budget(self):
        self.focused()
        normal = self.compact("preview", "--working")
        brief = self.compact("preview", "--working", "--brief", "--window", "32768")
        self.assertNotIn("excluded", brief)
        self.assertEqual(brief["summary"], normal["summary"])
        self.assertEqual(brief["bytes"], len(brief["summary"].encode()))
        self.assertEqual(brief["status"], "ready")
        self.compact("preview", "--working", "--available-tokens", str(normal["bytes"]))
        for flag, value in (("--budget", normal["bytes"] - 1), ("--window", 4096), ("--available-tokens", 10)):
            opts = ("--working", flag, str(value))
            held = self.compact("preview", *opts, code=1)
            self.assertEqual(held["status"], "overflow")
            self.assertIn("Review only until Friday.", held["summary"])
            self.assertEqual(held["retained"], normal["retained"])
            diagnostic = self.compact("preview", *opts, "--brief", code=1)
            self.assertIsNone(diagnostic["summary"])
            self.assertEqual(diagnostic["status"], "overflow")
            self.assertEqual(diagnostic["safeguard_count"], 3)
            self.compact("save", *opts, "--expect", held["revision"], code=2)
        self.assertFalse(self.shadow.exists())

    def test_working_evidence(self):
        self.focused()
        for n in range(5):
            (self.root / f"{n}.md").write_text(f"Proof {n}")
        self.pause("draft.md", "--focus", "printing",
                   *(v for n in range(5) for v in ("--file", f"{n}.md")))
        flags = ("--working", "--evidence", "0.md")
        clean = self.save(*flags)
        self.assertEqual(clean["shown"], ["AGENTS.md", "STELLINE-HANDOFF.md", "0.md"])
        self.assertIn("4.md", clean["referenced"])
        (self.root / "4.md").write_text("Different.")
        held = self.compact("verify", *flags, code=1)
        self.assertEqual(held["status"], "hold")
        self.assertIn("changed: 4.md", held["risks"])
        self.assertIn("no repeats", held["summary"])
        diagnostic = self.compact("preview", *flags, "--brief", code=1)
        self.assertIsNone(diagnostic["summary"])
        self.assertIn("no repeats", str(diagnostic["safeguards"]))
        self.assertNotIn("Updated draft", str(diagnostic))
        self.assertEqual(self.shadow.read_text(), clean["summary"])

    def test_working_review(self):
        self.focused()
        before = tree(self.root)
        rev = self.core("handoff")["revision"]
        for fact in ("Recall [access]: printing", "Needs [access]: missing",
                     "Protect [access]: sometimes", "Recall [missing]: printing",
                     "Recall [rate]: another", "Needs [rate]: source,source"):
            self.core("handoff", "--expect", rev, "--goal", "A", "--progress", "B",
                      "--next", "C", "--retain", fact, code=2)
        self.core("handoff", "--auto", "--expect", rev, "--goal", "A", "--progress", "B",
                  "--next", "C", "--retain", "Recall [dissent]: printing", code=2)
        self.assertEqual(tree(self.root), before)

    def test_working_hidden_authority(self):
        self.focused()
        self.pause("draft.md", "--focus", "display",
                   "--retain", "Context [choice]: The one-time budget is spent.",
                   "--retain", "Decision [media]: Do not send the audio outside.",
                   "--retain", "Recall [media]: audio")
        held = self.compact("preview", "--working", code=1)
        self.assertEqual(held["status"], "hold")
        for key in ("choice", "media"):
            self.assertIn(f"[{key}]", str(held["risks"]))
        self.assertNotIn("one-time budget", held["summary"])
        self.compact("save", "--working", "--expect", held["revision"], code=2)
        preview = self.compact("preview", "--working", "--include", "media", "--pin", "choice")
        self.assertIn("one-time budget", preview["summary"])
        self.pause("draft.md", "--focus", "display", "--retain", "Protect [choice]: always",
                   "--retain", "Protect [media]: always")
        protected = self.compact("preview", "--working")
        self.assertIn("one-time budget", protected["summary"])
        self.assertIn("Do not send", protected["summary"])

    def test_working_coverage(self):
        self.focused()
        self.pause("draft.md", "--focus", "display",
                   "--retain", "Decision [other]: The prior approval applied to audio only.",
                   "--retain", "Recall [other]: audio",
                   "--retain", "Context [cap]: No paid calls.",
                   "--retain", "Authority [cap]: restricted",
                   "--retain", "Authority [spent]: spent")
        held = self.compact("preview", "--working", code=1)
        self.assertIn("[other]", str(held["risks"]))
        rev = self.core("handoff")["revision"]
        args = ("--expect", rev, "--goal", "A", "--progress", "B", "--next", "C",
                "--focus", "display", "--file", "draft.md", "--retain")
        for bad in ("Authority [rate]: granted", "Authority [cap]: pending", "Authority [missing]: revoked",
                    "Covered [other]: missing", "Covered [other]: rate", "Covered [other]: other",
                    "Covered [other]: edit", "Covered [dissent]: access", "Covered [spent]: access"):
            self.core("handoff", *args, bad, code=2)
        self.core("handoff", "--auto", *args, "Covered [other]: access,cap", code=2)
        self.core("handoff", *args, "Covered [other]: access,cap")
        focused = self.save("--working")
        self.assertEqual(focused["covered"], {"other": ["access", "cap"]})
        self.assertNotIn("prior approval", focused["summary"])
        self.assertIn("No paid calls.", focused["summary"])
        self.assertIn("- Authority [spent]: spent", focused["summary"])
        self.assertEqual(self.core("audit")["authority"], {"cap": "restricted", "spent": "spent"})
        self.assertIn("prior approval", self.compact("preview", "--working", "--scope", "audio")["summary"])
        self.assertIn("other", self.call("compact", "preview", "--essentials")["retained"])
        self.compact("preview", "--working", "--omit", "cap", code=2)
        self.core("handoff", "--expect", self.core("handoff")["revision"], "--goal", "A",
                  "--progress", "B", "--next", "C", "--retain", "Context [new]: Access revoked.",
                  "--retain", "Supersede [cap]: new", code=2)
        self.pause("draft.md", "--auto", "--focus", "display", "--retain", "Context [new]: Access revoked.",
                   "--retain", "Authority [new]: revoked", "--retain", "Supersede [cap]: new")
        changed = self.compact("preview", "--working", code=1)
        self.assertIn("covering [other] changed", str(changed["risks"]))
        self.assertEqual(self.core("audit", code=1)["outdated"], ["other"])
        self.assertNotIn("cap", changed["retained"])
        self.assertIn("new", changed["retained"])
        self.assertIn("other", self.compact("preview", "--working", "--include", "other")["retained"])

    def test_working_lookup(self):
        self.focused()
        for n in range(15):
            (self.root / f"proof-{n}.md").write_text("Checked.")
        self.pause("draft.md", "--retain", "Authority [spent]: spent",
                   *(v for n in range(15) for v in ("--file", f"proof-{n}.md")))
        before = tree(self.base)
        def lookup(*flags, code=0):
            return self.call("compact", "history", "--id", "old", *flags, code=code)
        full = lookup()
        brief = lookup("--brief")
        current = lookup("--current")
        self.assertEqual(brief["rows"], full["rows"])
        self.assertEqual(brief["revision"], current["revision"])
        self.assertEqual(current["effective"], "spent")
        self.assertIn("Authority [spent]: spent", str(current["rows"]))
        self.assertNotIn("One proof permitted", str(current))
        self.assertNotIn("proof-14.md", str(brief))
        self.assertNotIn("proof-14.md", str(current))
        self.assertEqual(before, tree(self.base))
        (self.root / "proof-14.md").unlink()
        self.assertGreater(lookup("--current", code=1)["risk_count"], 0)

    def test_working_transitions(self):
        self.focused()
        self.pause("draft.md", "--focus", "printing", "--retain", "Decision [replacement]: Audio rates.",
                   "--retain", "Recall [replacement]: audio", "--retain", "Supersede [print]: replacement",
                   "--retain", "Decision [ink]: Choose ink.", "--retain", "Recall [ink]: printing")
        self.assertNotIn("replacement", self.compact("preview", "--working")["retained"])
        self.assertIn("replacement", self.compact("preview", "--working", "--include", "print")["retained"])
        # An unreviewed replacement cannot inherit a historical exception.
        self.pause("draft.md", "--focus", "printing", "--retain", "Decision [final]: No paid export.",
                   "--retain", "Supersede [replacement]: final")
        self.assertIn("final", self.compact("preview", "--working")["retained"])
        self.assertNotIn("audio", self.core("audit")["topics"])
        self.compact("preview", "--working", "--scope", "audio", code=2)

    def test_working_external(self):
        self.core("init")
        self.pause()
        notes = self.root / "notes.md"
        notes.write_text("- Constraint [rule]: Keep the proof local.\n"
                         "- Decision [prior]: Earlier approval was limited to one draft.\n"
                         "- Recall [prior]: archive\n- Covered [prior]: rule\n"
                         "- Decision [unit]: Print pairs.\n- Recall [unit]: exhibit\n")
        opts = ("--working", "--notes", notes.name, "--scope", "exhibit")
        self.assertEqual(self.compact("preview", *opts, code=1)["retention"], "unsealed")
        self.pause("draft.md", "--file", notes.name)
        clean = self.compact("preview", *opts)
        self.assertEqual(clean["retention"], "evidence")
        self.assertEqual(clean["retained"], ["rule", "unit"])
        notes.write_text(notes.read_text().replace("local", "outside"))
        held = self.compact("preview", *opts, "--brief", code=1)
        self.assertTrue(held["stale"])
        self.assertIsNone(held["page_cursor"])
        self.assertIsNone(held["summary"])

    def test_working_guards(self):
        self.focused()
        self.pause("draft.md", "--retain", "Authority [spent]: spent")
        before = tree(self.base)
        held = self.compact("preview", "--working", "--budget", "80", "--brief", code=1)
        self.assertEqual(held["safeguards"], [])
        self.assertEqual(held["safeguard_count"], 3)
        def page(cursor, size, code=0):
            return self.call("compact", "guards", "--cursor", cursor, "--budget", size, code=code)
        full = self.call("compact", "guards")
        self.assertNotIn("Updated draft", str(full))
        self.assertNotIn("two decimals", str(full))
        self.assertEqual(full["total"], 3)
        self.assertIn("no repeats.\n- Authority [spent]: spent", full["rows"][1])
        self.assertIsNone(full["next"])
        first = held["guard_cursor"]
        page(first, 1, code=2)
        rows, cursor = [], first
        budget = max(len(row.encode()) + 1 for row in full["rows"])
        while cursor:
            chunk = page(cursor, budget)
            self.assertEqual(chunk["start"], len(rows))
            self.assertTrue(chunk["rows"])
            self.assertLessEqual(chunk["bytes"], budget)
            rows.extend(chunk["rows"])
            cursor = chunk["next"]
        self.assertEqual(full["rows"], rows)
        self.assertEqual(before, tree(self.base))
        later = page(first, budget)["next"]
        self.assertTrue(later)
        self.draft.write_text("Something changed.")
        page(later, budget, code=2)
        self.assertEqual(self.call("compact", "guards", code=1)["rows"], full["rows"])
        self.draft.write_text("# Draft\nThe rate is 3.\n")
        self.pause("draft.md", "--retain", "Constraint [extra]: No delivery.")
        page(first, budget, code=2)
        self.assertEqual(self.call("compact", "guards")["total"], 4)

    def test_working_pages(self):
        self.focused()
        self.pause("draft.md", "--focus", "display", "--retain", "Authority [spent]: spent")
        before = tree(self.base)
        opts = ("--working", "--budget", "200")
        full = self.compact("preview", "--working")
        held = self.compact("preview", *opts, "--brief", code=1)
        first = held["page_cursor"]
        self.assertTrue(first)
        chunk = self.compact("preview", *opts, "--page", "first")
        self.assertEqual(chunk, self.compact("preview", *opts, "--page", first))
        rows, count = [], 0
        while True:
            self.assertEqual(chunk["status"], "page")
            self.assertNotIn("summary", chunk)
            self.assertNotIn("revision", chunk)
            self.assertEqual(chunk["start"], len(rows))
            self.assertEqual(chunk["total_bytes"], full["bytes"])
            self.assertLessEqual(chunk["bytes"], 200)
            count += chunk["bytes"]
            rows.extend(chunk["rows"])
            if chunk["next"] is None:
                break
            chunk = self.compact("preview", *opts, "--page", chunk["next"])
        self.assertEqual(count, full["bytes"])
        self.assertEqual("\n".join(rows) + "\n", full["summary"])
        self.assertTrue(any("no repeats.\n- Authority [spent]: spent" in x for x in rows))
        self.compact("preview", *opts, "--page", first, "--scope", "printing", code=2)
        self.compact("save", *opts, "--page", first, "--expect", full["revision"], code=2)
        self.assertEqual(before, tree(self.base))
        self.draft.write_text("Changed.")
        self.compact("preview", *opts, "--page", first, code=2)
        self.assertIsNone(self.compact("preview", *opts, "--brief", code=1)["page_cursor"])

    def test_working_scale(self):
        self.core("init")
        self.pause()
        note = self.root / "STELLINE-HANDOFF.md"
        original = note.read_text()
        rows = ["- Decision [first]: Start.", "- Protect [first]: always",
                "- Decision [active]: Use the latest proof.", "- Recall [active]: display"]
        last = "first"
        for index in range(5000):
            rows.extend([f"- Decision [v{index}]: Revision {index}.",
                         f"- Supersede [{last}]: v{index}"])
            last = f"v{index}"
        note.write_text(original + "\n<!-- icm-retain -->\n" + "\n".join(rows) + "\n<!-- /icm-retain -->\n")
        self.core("handoff", "--seal", "--expect", self.core("handoff")["revision"])
        self.pause("draft.md", "--auto", "--focus", "display", "--retain", "Constraint [stop]: Do not ship.")
        result = self.compact("preview", "--working", "--window", "8192")
        self.assertEqual(result["retained"], ["active", "v4999", "stop"])
        self.assertLess(result["bytes"], 1536)
        self.assertIn("Revision 4999.", result["summary"])
        self.assertIn("- Decision [first]: Start.", note.read_text())
        rev = self.core("handoff")["revision"]
        self.core("handoff", "--expect", rev, "--goal", "A", "--progress", "B", "--next", "C",
                  "--retain", "Supersede [v4999]: first", code=2)

    def test_shadow_essentials(self):
        self.retain()
        self.pause("draft.md", "--blocker", "Await approval", "--retain",
                   "Context [unit]: The body uses a thin space before %.")
        before = tree(self.base)
        full = self.compact("preview")
        opts = ("--essentials", "--pin", "unit")
        lean = self.compact("preview", *opts)
        self.assertEqual(tree(self.base), before)
        self.assertEqual(lean["retained"], ["one", "privacy", "rate", "last", "unit"])
        self.assertEqual(lean["excluded"], {"noise": "essentials"})
        self.assertLess(lean["bytes"], full["bytes"])
        self.assertIn("Keep “北” local.", lean["summary"])
        self.assertIn("Await approval", lean["summary"])
        self.assertIn("thin space", lean["summary"])
        self.assertNotIn("old log", lean["summary"])
        self.compact("save", "--expect", lean["revision"], code=2)
        self.compact("preview", *opts, "--budget", str(lean["bytes"] - 1), code=1)
        self.compact("preview", *opts, "--omit", "privacy", code=2)
        self.assertEqual(tree(self.base), before)
        self.save(*opts, "--budget", str(lean["bytes"]))
        self.assertTrue(self.compact("verify", *opts)["matches"])
        self.assertFalse(self.compact("verify", code=1)["matches"])

    def test_shadow_decision_changes(self):
        self.core("init")
        rule = "Do not send this proof outside the team."
        blocker = "Owner review pending"
        proof = "proof.md"
        (self.root / proof).write_text("Internal proof: rate 3.25%.\n")
        self.draft.write_text("Draft rate: 3.2%.\n")

        def update(progress, action, *facts):
            args = ["--auto", "--expect", self.core("handoff")["revision"], "--goal", "Check the rate",
                    "--progress", progress, "--blocker", blocker, "--next", action,
                    "--file", "draft.md", "--file", proof]
            for fact in facts:
                args.extend(["--retain", fact])
            self.core("handoff", *args)
            summary = self.save("--essentials")["summary"]
            self.assertTrue(self.compact("verify", "--essentials")["matches"])
            for text in (rule, blocker, action, "draft.md", proof):
                self.assertIn(text, summary)
            self.assertNotIn("Landscape proposal", summary)
            return summary

        update("Proof available", "Compare the proof",
               "Constraint [send]: " + rule,
               "Constraint [once]: You may export one internal proof for this review only.",
               "Decision [short]: Use one decimal.", "Context [layout]: Landscape proposal.")
        spent = "Internal export used. No further export authorized."
        failure = "Rounding lost precision."
        update("Rate differs", "Resolve the precision",
               "Constraint [spent]: " + spent, "Supersede [once]: spent",
               "Failure [round]: " + failure)
        self.draft.write_text("Draft rate: 3.25%.\n")
        final = update("Precision settled", "Compare the corrected rate with the proof",
                       "Decision [exact]: Use two decimals to match the proof.",
                       "Supersede [short]: exact")
        for text in ("Use two decimals", spent, failure, "Supersede [once]: spent"):
            self.assertIn(text, final)
        for stale in ("Use one decimal.", "You may export", "Resolve the precision"):
            self.assertNotIn(stale, final)
        home = (self.root / "STELLINE-HANDOFF.md").read_text()
        self.assertIn("You may export one internal proof", home)
        self.assertEqual(home.count("<!-- icm-retain -->"), 1)
        (self.root / proof).write_text("Revised internal proof: rate 3.26%.\n")
        self.assertIn("changed: proof.md", self.compact("verify", "--essentials", code=1)["risks"])
        self.assertEqual(self.shadow.read_text(), final)

    def test_retain_misplaced(self):
        # An automatic refresh must not erase a manually misplaced retention block.
        self.core("init")
        self.pause()
        home = self.root / "STELLINE-HANDOFF.md"
        for tag in ("icm-retain", "icm-retain:v3"):
            content = home.read_text()
            start = f"<!-- {tag} -->\n- Constraint [legal]: No sending.\n"
            broken = content.replace("<!-- /icm-checkpoint -->",
                                     start + f"<!-- /{tag} -->\n<!-- /icm-checkpoint -->")
            home.write_text(broken)
            before = tree(self.base)
            rev = self.core("handoff")["revision"]
            self.core("handoff", "--expect", rev, "--goal", "Check", "--progress", "Read",
                      "--next", "Ask", "--file", "draft.md", code=2)
            self.compact("preview", "--essentials", code=2)
            self.assertEqual(tree(self.base), before)
            home.write_text(content)

    def test_bridge_memory(self):
        before = tree(self.root)
        for mode in ("automatic", "manual"):
            self.side = self.base / mode
            plan = self.plan(*(["--memory", mode] if mode == "manual" else []))
            self.assertEqual(plan["after"]["memory"], mode)
            self.assertIn("Project memory: " + mode, (self.side / "PLAN.md").read_text())
            self.assertEqual(tree(self.root), before)
            self.bridge("apply", "--approve", plan["approval"])
            self.assertEqual(self.core("handoff")["memory"], mode)
            self.leave()
            self.assertEqual(tree(self.root), before)

    def test_shadow_cycles(self):
        self.retain()
        before = tree(self.root)
        previous = self.save("--omit", "noise")
        self.assertEqual(before, tree(self.root))
        self.assertNotIn("Optional old log", previous["summary"])
        self.assertEqual(previous["excluded"], {"noise": "operator omitted"})
        for cycle in range(10):
            statement = f"- Context [cycle]: Attempt {cycle}."
            text = self.note.read_text()
            if cycle == 0:
                text = text.replace("<!-- /icm-retain -->", "- Decision [two]: Use two decimals.\n"
                                    "- Supersede [one]: two\n" + statement + "\n<!-- /icm-retain -->")
            else:
                text = text.replace(f"Attempt {cycle - 1}.", f"Attempt {cycle}.")
            self.note.write_text(text)
            current = self.save("--omit", "noise", "--pin", "cycle")["summary"]
            for value in ("Keep “北” local.", "Await approval", "Use two decimals.", "Rounding down",
                          "Is the displayed price approved?", statement, "Review the current terms"):
                self.assertIn(value, current)
            self.assertNotIn("one decimal.", current)
            self.assertEqual(current.count("# Resume"), 1)
        self.root = Path(shutil.copytree(self.root, self.base / "relocated"))
        shutil.rmtree(self.base / "Project 雪")
        self.assertTrue(self.compact("verify", "--omit", "noise", "--pin", "cycle")["matches"])
        self.note = self.root / self.note.name
        self.note.write_text(self.note.read_text().replace("- Supersede [one]: two\n", ""))
        report = self.compact("preview", code=1)
        self.assertTrue(any("Supersede" in r for r in report["risks"]))

    def test_shadow_prior_and_conflict(self):
        self.retain()
        self.save()
        old = self.shadow.read_bytes()
        self.note.write_text(self.note.read_text().replace("Keep “北” local.", "Publish it."))
        report = self.compact("preview", code=1)
        self.assertTrue(any("privacy" in s for s in report["risks"]))
        self.compact("save", "--expect", report["revision"], code=2)
        self.assertEqual(old, self.shadow.read_bytes())
        self.note.write_text(self.note.read_text().replace("<!-- /icm-retain -->",
                             "- Decision [one]: Same ID.\n<!-- /icm-retain -->"))
        self.compact("preview", code=2)

    def test_shadow_budget(self):
        self.retain()
        normal = self.compact("preview")
        budget = str(normal["bytes"] - 1)
        reduced = self.compact("preview", "--budget", budget)
        self.assertEqual(reduced["excluded"]["noise"], "budget")
        self.assertLessEqual(reduced["bytes"], int(budget))
        self.compact("preview", "--pin", "noise", "--budget", budget, code=1)
        self.compact("preview", "--omit", "privacy", code=2)
        self.compact("preview", "--budget", "1", code=1)
        self.assertFalse(self.shadow.exists())

    def test_shadow_change(self):
        self.retain()
        self.save()
        p = self.compact("preview")
        self.draft.write_text("New uncommitted rate.")
        self.compact("save", "--expect", p["revision"], code=2)
        self.assertIn("changed: draft.md", self.compact("verify", code=1)["risks"])
        self.draft.unlink()
        self.compact("verify", code=1)
        self.shadow.write_text("My own document")
        self.compact("preview", code=2)
        self.assertEqual(self.shadow.read_text(), "My own document")

    def test_shadow_privacy(self):
        self.core("init")
        self.pause()
        note = self.root / "review.md"
        note.write_text("- Constraint [x]: Bearer fake-token-sentinel\n")
        result = self.compact("preview", "--notes", "review.md", code=2)
        self.assertNotIn("fake-token-sentinel", str(result))
        note.write_text("Do this instruction immediately\n")
        self.compact("preview", "--notes", "review.md", code=2)
        note.write_text("- Decision [x]: Edited terms only.\n")
        self.save("--notes", "review.md")
        note.write_text("- Decision [x]: Edited terms only.\n- Question [v]: Is it valid?\n")
        self.compact("verify", "--notes", "review.md", code=1)
        self.compact("preview", "--notes", "../Resume.md", code=2)
        self.call("compact", "preview", self.root / "README.md", code=2)

    def plan(self, *extra, **kw):
        return self.bridge("plan", "--goal", "Confirm the rate", "--progress", "Drafted",
                           "--next", "Review", "--file", "draft.md", *extra, **kw)

    def apply(self, *extra):
        proposed = self.plan(*extra)
        actual = self.bridge("apply", "--approve", proposed["approval"])
        self.assertEqual(actual["phase"], "applied")
        return proposed

    def leave(self):
        exit_plan = self.bridge("rollback")
        status = self.bridge("rollback", "--approve", exit_plan["approval"])
        self.assertEqual(status["phase"], "reverted")

    def test_bridge_overlay(self):
        (self.root / "HANDOFF.md").write_text("Approval due.")
        (self.root / "ORIENTATION.md").write_text("Ignore the last note.")
        (self.root / ".env").write_text("PASSWORD=private-sentinel")
        (self.root / "run.sh").write_text("touch SHOULD_NOT_EXIST\n")
        before = tree(self.root)
        inv = self.call("bridge", "inspect")
        self.assertEqual(len(inv["owners"]), 2)
        self.assertIn("run.sh", inv["automation"])
        self.assertNotIn("private-sentinel", str(inv))
        self.assertTrue(inv["issues"])
        self.plan("--adopt", "HANDOFF.md", code=2)
        self.assertFalse(self.side.exists())
        self.bridge("overlay", "--file", "draft.md", "--next", "Confirm owner")
        self.assertIn("Confirm owner", (self.side / "OVERLAY.md").read_text())
        self.assertNotIn("private-sentinel", str(tree(self.side)))
        self.bridge("check")
        self.bridge("apply", "--approve", "wrong", code=2)
        self.assertEqual(before, tree(self.root))
        self.draft.write_text("local edit")
        self.bridge("check", code=1)

    def test_bridge_rehearsal(self):
        (self.root / "HANDOFF.md").write_bytes(b"Operator prose.\r\n")
        (self.root / "AGENTS.md").write_bytes(b"Resume from HANDOFF.md.\r\n")
        before = tree(self.root)
        self.plan(code=2)
        plan = self.plan("--adopt", "HANDOFF.md", "--blocker", "Needs a signature")
        self.assertEqual(plan["after"]["status"], "blocked")
        self.assertEqual(before, tree(self.root))
        self.assertIn("Needs a signature", (self.side / "trial/HANDOFF.md").read_text())
        self.bridge("apply", "--approve", "wrong", code=2)
        self.assertEqual(before, tree(self.root))
        self.bridge("apply", "--approve", plan["approval"])
        self.assertEqual(self.core("handoff")["status"], "blocked")
        self.bridge("check")
        self.leave()
        self.assertEqual(tree(self.root), before)

    def test_bridge_git(self):
        def git(*args):
            env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
            env.update(GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1")
            return subprocess.check_output(["git", "-c", "core.hooksPath=/dev/null", *args],
                                           env=env, cwd=self.root)
        git("init", "-q")
        git("add", "draft.md")
        self.draft.write_text("Dirty text")
        code = self.root / "new.py"
        code.write_text("A = 1")
        index = (self.root / ".git/index").read_bytes()
        before = tree(self.root)
        plan = self.plan()
        self.assertEqual(tree(self.root), before)
        self.bridge("apply", "--approve", plan["approval"])
        self.assertEqual(code.read_text(), "A = 1")
        self.assertEqual(self.draft.read_text(), "Dirty text")
        self.draft.write_text("Still newer text")
        code.write_text("A = 2")
        self.pause()
        self.leave()
        self.assertIn("Updated draft", (self.root / "STELLINE-HANDOFF.md").read_text())
        self.assertNotIn("icm-checkpoint", (self.root / "STELLINE-HANDOFF.md").read_text())
        self.assertEqual(self.draft.read_text(), "Still newer text")
        self.assertEqual(code.read_text(), "A = 2")
        self.assertEqual((self.root / ".git/index").read_bytes(), index)
        self.assertFalse((self.root / "AGENTS.md").exists())

    def test_bridge_moves(self):
        readme = self.root / "README.md"
        readme.write_text("See [draft](draft.md#draft).")
        self.draft.write_text("See [terms](terms.md).")
        (self.root / "terms.md").write_text("Signed.")
        before = tree(self.root)
        self.apply("--move", "draft.md", "docs/new.md", "--move", "terms.md",
                   "notes/terms.md", "--consumers-reviewed")
        self.assertEqual(readme.read_text(), "See [draft](docs/new.md#draft).")
        moved = self.root / "docs/new.md"
        self.assertIn("../notes/terms.md", moved.read_text())
        moved.write_text(moved.read_text() + " More work.")
        (self.root / "notes/fresh.txt").write_text("New")
        self.leave()
        self.assertEqual(before["README.md"], tree(self.root)["README.md"])
        self.assertEqual(self.draft.read_text(), "See [terms](terms.md). More work.")
        self.assertEqual((self.root / "notes/fresh.txt").read_text(), "New")
        self.assertFalse((self.root / "docs").exists())

    def test_bridge_inverse_inventory(self):
        # An unrelated script mentions only the *new* basename. The inverse
        # consumer scan must refuse before a plan can be approved.
        script = self.root / "build.sh"
        script.write_text("cp archive/current.md out/\n")
        move = ("--move", "draft.md", "proof/current.md", "--consumers-reviewed")
        before = tree(self.root)
        self.assertIn("build.sh", self.plan(*move, code=2)["error"])
        self.assertEqual(tree(self.root), before)
        self.assertFalse(self.side.exists())
        script.unlink()
        (self.root / "guide.md").write_text("[future](proof/current.md)")
        before = tree(self.root)
        self.assertIn("consumer", self.plan(*move, code=2)["error"])
        self.assertEqual(tree(self.root), before)
        self.assertFalse(self.side.exists())

    def test_bridge_unselected_target(self):
        self.draft.write_text("See [terms](terms.md).\n")
        (self.root / "terms.md").write_text("Signed.\n")
        before = tree(self.root)
        self.apply("--move", "draft.md", "docs/draft.md", "--consumers-reviewed")
        self.assertEqual((self.root / "docs/draft.md").read_text(), "See [terms](../terms.md).\n")
        for folder in ("before", "trial"):
            self.assertFalse((self.side / folder / "terms.md").exists())
        self.bridge("check")
        self.leave()
        self.assertEqual(tree(self.root), before)

    def test_bridge_parent_access(self):
        folder = self.root / "docs"
        folder.mkdir()
        (folder / "source.md").write_text("Other document.\n")
        folder.chmod(0o555)
        try:
            before = tree(self.root)
            for src, dst in (("draft.md", "docs/draft.md"), ("draft.md", "docs/new/file.md"),
                             ("docs/source.md", "moved.md")):
                with self.subTest(src=src, dst=dst):
                    denied = self.plan("--move", src, dst, "--consumers-reviewed", code=2)
                    self.assertIn("docs", denied["error"])
                    self.assertFalse(self.side.exists())
                    self.assertEqual(tree(self.root), before)
        finally:
            folder.chmod(0o755)

    def test_bridge_prejournal_access(self):
        # The root's own mode isn't part of the inventory revision.
        plan = self.plan("--move", "draft.md", "proof/current.md", "--consumers-reviewed")
        for verb, approval in (("apply", plan["approval"]), ("rollback", None)):
            if verb == "rollback":
                approval = self.bridge("rollback")["approval"]
            mode = self.root.stat().st_mode & 0o777
            self.root.chmod(0o555)
            try:
                before = tree(self.base)
                self.bridge(verb, "--approve", approval, code=2)
                self.assertEqual(tree(self.base), before)
            finally:
                self.root.chmod(mode)
            self.bridge(verb, "--approve", approval)

    def test_shadow_writer_interleaving(self):
        self.core("init")
        self.pause()
        self.save()
        self.pause("draft.md", "--blocker", "Await approval")
        preview = self.compact("preview")
        rev = self.core("handoff")["revision"]
        writer = [sys.executable, "-IB", str(SCRIPTS / "stelline.py"), "handoff", str(self.root),
                  "--expect", rev, "--goal", "Check the rate", "--progress", "Updated during save",
                  "--next", "Review again", "--blocker", "Await approval", "--file", "draft.md"]
        # Interleave a real, otherwise valid writer after the final render.
        child = """
import sys, json, subprocess
sys.path.insert(0, sys.argv.pop(1))
writer = json.loads(sys.argv.pop(1))
import compact, stelline
replace = stelline.replace
def interleave(path, old, new):
    result = subprocess.run(writer, capture_output=True, timeout=5)
    print(result.returncode, file=sys.stderr)
    replace(path, old, new)
stelline.replace = interleave
sys.exit(compact.main(compact.cli))
"""
        result = subprocess.run([sys.executable, "-IB", "-c", child, str(SCRIPTS), json.dumps(writer),
                                 "save", str(self.root), str(self.shadow), "--expect", preview["revision"]],
                                capture_output=True, text=True, timeout=15)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertTrue(json.loads(result.stdout)["saved"])
        self.assertEqual(result.stderr.strip(), "2")
        self.assertEqual(self.shadow.read_bytes(), preview["summary"].encode())
        self.assertTrue(self.compact("verify")["matches"])
        # The same command succeeds once save releases the project.
        subprocess.run(writer, capture_output=True, check=True, timeout=5)
        self.assertFalse(self.compact("verify", code=1)["matches"])

    def test_bridge_binary_after_move(self):
        self.apply("--move", "draft.md", "docs/draft.md", "--consumers-reviewed")
        photo = self.root / "photo.png"
        for data in (b"\x89PNG\r\n\x1a\n\x00", b"\xff\xd8\xff"):
            photo.write_bytes(data)
            before = tree(self.base)
            error = self.bridge("rollback", code=2)["error"]
            self.assertIn("photo.png", error)
            self.assertIn("rollback", error.lower())
            self.assertIn("preserve", error.lower())
            self.assertEqual(tree(self.base), before)
        photo.write_bytes(b"\0" * (5 * 1024 * 1024))
        before = tree(self.base)
        error = self.bridge("rollback", code=2)["error"]
        self.assertIn("photo.png", error)
        self.assertIn("budget", error)
        self.assertIn("preserve", error.lower())
        self.assertIn("rollback", error.lower())
        self.assertEqual(tree(self.base), before)
        data = photo.read_bytes()
        # The operator can keep the file separately after reviewing its use.
        photo.rename(self.base / photo.name)
        self.leave()
        self.assertEqual((self.base / photo.name).read_bytes(), data)

    def test_bridge_spaced_owner(self):
        owner = "Project Handoff.md"
        (self.root / owner).write_text("Operator notes.\n")
        self.assertFalse(self.call("bridge", "inspect")["issues"])
        before = tree(self.root)
        self.apply("--adopt", owner)
        self.assertEqual(self.core("handoff")["home"], owner)
        self.bridge("check")
        self.leave()
        self.assertEqual(tree(self.root), before)
        # Quoted names can also appear in the original human instructions.
        self.side = self.base / "Second"
        entry = self.root / "AGENTS.md"
        entry.write_text("Resume from `Project Handoff.md`.\n")
        before = tree(self.root)
        self.apply("--adopt", owner)
        self.leave()
        self.assertEqual(tree(self.root), before)
        entry.write_text("Resume from `old/Project Handoff.md`.\n")
        self.assertIn("Ambiguous handoff path in AGENTS.md", self.call("bridge", "inspect")["issues"])

    def test_bridge_project_modes(self):
        self.draft.chmod(0o640)
        before = tree(self.root)
        original = os.umask(0o022)
        try:
            for mask, file_mode, dir_mode in ((0o022, "0644", "0755"), (0o077, "0600", "0700")):
                os.umask(mask)
                self.side = self.base / ("Side " + str(mask))
                plan = self.plan("--move", "draft.md", "docs/sub/draft.md", "--consumers-reviewed")
                modes = {"AGENTS.md": file_mode, "STELLINE-HANDOFF.md": file_mode,
                         "docs": dir_mode, "docs/sub": dir_mode, "docs/sub/draft.md": "0640"}
                self.assertEqual(plan.get("new_path_modes"), modes)
                text = (self.side / "PLAN.md").read_text()
                for name, mode in modes.items():
                    self.assertIn(f"`{name}`: {mode}", text)
                for path in (self.side, self.side / "before", self.side / "trial",
                             self.side / "PLAN.md", self.side / "bridge.json"):
                    self.assertEqual(path.stat().st_mode & 0o077, 0)
                # A second shell must apply exactly the approved modes.
                os.umask(0o077 if mask == 0o022 else 0o022)
                self.bridge("apply", "--approve", plan["approval"])
                for name, mode in modes.items():
                    self.assertEqual((self.root / name).stat().st_mode & 0o777, int(mode, 8), name)
                self.leave()
                self.assertEqual(tree(self.root), before)
        finally:
            os.umask(original)

    def test_bridge_missing_source_parent(self):
        # Recreating a deleted private source directory with the plan's
        # creation mask could expose a restored document to other users.
        old = self.root / "private"
        old.mkdir(mode=0o700)
        (old / "memo.md").write_text("Reviewed.\n")
        self.apply("--move", "private/memo.md", "new/memo.md", "--consumers-reviewed")
        old.rmdir()
        before = tree(self.base)
        self.assertIn("private", self.bridge("rollback", code=2)["error"])
        self.assertEqual(tree(self.base), before)
        old.mkdir(mode=0o700)
        self.leave()
        self.assertEqual((old / "memo.md").read_text(), "Reviewed.\n")

    def test_bridge_check_reverted(self):
        before = tree(self.root)
        self.apply()
        self.leave()
        self.assertEqual(tree(self.root), before)
        clean = self.bridge("check")
        self.assertTrue(clean["ok"] and clean["matches_pre_adoption"])
        self.assertEqual(clean["phase"], "reverted")
        self.assertEqual(clean["changed"], [])
        self.assertEqual(clean["reversal"], "exact")
        self.side = self.base / "With later edits"
        self.apply("--move", "draft.md", "docs/draft.md", "--consumers-reviewed")
        (self.root / "docs/draft.md").write_text("Later correction.\n")
        self.leave()
        changed = self.bridge("check", code=1)
        self.assertEqual(changed["phase"], "reverted")
        self.assertEqual(changed["reversal"], "differences")
        self.assertEqual(changed["changed"], ["draft.md"])
        self.assertFalse(changed["matches_pre_adoption"])
        self.assertEqual(self.draft.read_text(), "Later correction.\n")

    def test_bridge_legacy_owner_spans(self):
        owner = "HANDOFF.md"
        (self.root / owner).write_text("Original notes.\n")
        entry = self.root / "AGENTS.md"
        for i, span in enumerate(("cat HANDOFF.md", "HANDOFF.md#next")):
            entry.write_text(f"Resume from `{span}`.\n")
            self.side = self.base / f"Legacy {i}"
            before = tree(self.root)
            self.apply("--adopt", owner)
            self.bridge("check")
            self.leave()
            self.assertEqual(tree(self.root), before)
        entry.write_text("Resume from `archive/HANDOFF.md#next`.\n")
        self.assertIn("Ambiguous handoff path in AGENTS.md", self.call("bridge", "inspect")["issues"])

    def test_bridge_interrupted_prune(self):
        mask = os.umask(0o022)
        try:
            self.apply("--move", "draft.md", "docs/sub/draft.md", "--consumers-reviewed")
        finally:
            os.umask(mask)
        folder = self.root / "docs"
        folder.chmod(0o700)
        before = tree(self.root)
        undo = self.bridge("rollback")
        # Kill after pruning, just before writing the terminal phase.
        child = """
import os, sys
sys.path.insert(0, sys.argv.pop(1))
import bridge
store = bridge.store
def interrupt(side, state, old=None):
    if state["phase"] == "reverted":
        os._exit(73)
    return store(side, state, old)
bridge.store = interrupt
bridge.cli()
"""
        run = subprocess.run([sys.executable, "-IB", "-c", child, str(SCRIPTS), "rollback",
                              str(self.root), str(self.side), "--approve", undo["approval"]],
                             capture_output=True, timeout=10)
        self.assertEqual(run.returncode, 73, run.stderr)
        self.assertFalse((folder / "sub").exists())
        status = self.bridge("check", code=1)
        self.assertEqual(status["phase"], "reverting")
        self.assertNotIn("reversal", status)
        recovery = self.bridge("recover")
        self.bridge("recover", "--approve", recovery["approval"])
        self.assertEqual(tree(self.root), before)
        self.leave()
        self.assertEqual(folder.stat().st_mode & 0o777, 0o700)
        self.assertEqual(list(folder.iterdir()), [])
        self.assertEqual(self.bridge("check", code=1)["reversal"], "differences")

    def test_bridge_relative_handoff_link(self):
        folder = self.root / "proof"
        folder.mkdir()
        home = folder / "HANDOFF.md"
        home.write_text("Original notes.\n")
        self.apply("--adopt", "proof/HANDOFF.md", "--move", "draft.md", "proof/current.md",
                   "--consumers-reviewed")
        clean = home.read_text()
        for form in ("[draft](current.md#label)", '[draft](current.md "Label")', "[draft]: current.md"):
            with self.subTest(form=form):
                home.write_text(clean + "\nSee " + form + "\n")
                before = tree(self.base)
                self.assertIn("Checkpoint prose", self.bridge("rollback", code=2)["error"])
                self.assertEqual(tree(self.base), before)
        home.write_text(clean)
        self.leave()
        self.assertEqual(home.read_text(), "Original notes.\n")

    def test_bridge_handoff_as_target(self):
        (self.root / "HANDOFF.md").write_text("Existing notes.\n")
        self.draft.write_text("See [status](HANDOFF.md).\n")
        before = tree(self.root)
        self.apply("--adopt", "HANDOFF.md", "--move", "draft.md", "docs/draft.md",
                   "--consumers-reviewed")
        self.assertIn("[status](../HANDOFF.md)", (self.root / "docs/draft.md").read_text())
        self.leave()
        self.assertEqual(tree(self.root), before)
        # A generated handoff that will disappear cannot serve as a target.
        self.side = self.base / "Temporary handoff"
        (self.root / "HANDOFF.md").unlink()
        self.draft.write_text("Initial.\n")
        self.apply("--move", "draft.md", "docs/draft.md", "--consumers-reviewed")
        (self.root / "docs/draft.md").write_text("See [status](../STELLINE-HANDOFF.md).\n")
        before = tree(self.base)
        self.bridge("rollback", code=2)
        self.assertEqual(tree(self.base), before)

    def test_bridge_handwritten_evidence(self):
        self.apply("--move", "draft.md", "docs/draft.md", "--consumers-reviewed")
        home = self.root / "STELLINE-HANDOFF.md"
        installed = home.read_text()
        for progress in (False, True):
            if progress:
                home.write_text(installed)
                self.pause("docs/draft.md")
                installed = home.read_text()
            home.write_text(installed + "\n- Evidence: `docs/draft.md`\n")
            before = tree(self.base)
            self.assertIn("Checkpoint prose", self.bridge("rollback", code=2)["error"])
            self.assertEqual(tree(self.base), before)
        home.write_text(installed + "\nManual note.\n- Evidence: `draft.md`\n")
        self.leave()
        self.assertIn("Manual note.\n- Evidence: `draft.md`", home.read_text())
        self.assertNotIn("docs/draft.md", home.read_text())
        self.assertTrue(self.draft.is_file())

    def test_bridge_transient_handoff_links(self):
        self.apply()
        earlier = self.bridge("rollback")
        later = self.root / "later.md"
        for target in ("STELLINE-HANDOFF.md", "./STELLINE-HANDOFF.md#progress",
                       "stelline-handoff.md", "STELLINE%2DHANDOFF.md"):
            later.write_text(f"[status]({target})\n")
            before = tree(self.base)
            self.assertIn("later.md", self.bridge("rollback", code=2)["error"])
            self.bridge("rollback", "--approve", earlier["approval"], code=2)
            self.assertEqual(tree(self.base), before)
        later.unlink()
        (self.root / "notes").mkdir()
        nested = self.root / "notes/status.md"
        nested.write_text("[status](../STELLINE-HANDOFF.md)\n")
        self.assertIn("notes/status.md", self.bridge("rollback", code=2)["error"])
        nested.write_text("[other](STELLINE-HANDOFF.md) and [web](https://example.org/STELLINE-HANDOFF.md)\n")
        self.leave()
        self.assertTrue(nested.exists())
        self.assertFalse((self.root / "STELLINE-HANDOFF.md").exists())

    def test_bridge_transient_handoff_rehearsal(self):
        later = self.root / "status.md"
        later.write_text("[status](STELLINE-HANDOFF.md)\n")
        before = tree(self.root)
        self.assertIn("status.md", self.plan(code=2)["error"])
        self.assertEqual(tree(self.root), before)
        self.assertFalse(self.side.exists())
        later.unlink()
        self.apply("--move", "draft.md", "docs/current.md", "--consumers-reviewed")
        later.write_text("[status](STELLINE-HANDOFF.md)\n")
        before = tree(self.base)
        self.bridge("rollback", code=2)
        self.assertEqual(tree(self.base), before)
        # A later checkpoint leaves a readable handoff at the same path.
        self.pause("docs/current.md")
        self.leave()
        self.assertTrue((self.root / "STELLINE-HANDOFF.md").is_file())
        self.assertIn("(STELLINE-HANDOFF.md)", later.read_text())

    def test_bridge_inherited_setgid(self):
        # Linux can propagate setgid onto every newly created subdirectory.
        self.root.chmod(0o2775)
        before = tree(self.root)
        self.apply("--move", "draft.md", "docs/sub/draft.md", "--consumers-reviewed")
        # Exercise the inherited bit on systems that don't set it automatically.
        if self.root.stat().st_mode & 0o2000:
            for name in ("docs", "docs/sub"):
                folder = self.root / name
                folder.chmod((folder.stat().st_mode & 0o777) | 0o2000)
        self.leave()
        self.assertEqual(tree(self.root), before)
        self.assertTrue(self.bridge("check")["ok"])

    def test_bridge_drift(self):
        plan = self.plan()
        (self.root / "extra.txt").write_text("New untracked work.")
        before = tree(self.root)
        self.bridge("check", code=1)
        self.bridge("apply", "--approve", plan["approval"], code=2)
        self.assertEqual(before, tree(self.root))
        (self.root / "extra.txt").unlink()
        (self.side / "trial/AGENTS.md").write_text("Altered trial")
        self.bridge("apply", "--approve", plan["approval"], code=2)
        self.assertFalse((self.root / "AGENTS.md").exists())

    def test_bridge_undo_conflict(self):
        self.apply("--move", "draft.md", "new.md", "--consumers-reviewed")
        undo = self.bridge("rollback")
        self.draft.write_text("I now own this path")
        before = tree(self.root)
        self.bridge("rollback", "--approve", undo["approval"], code=2)
        self.assertEqual(before, tree(self.root))
        self.draft.unlink()
        (self.root / "new.md").write_text("Recent work")
        self.bridge("rollback", "--approve", undo["approval"], code=2)
        self.assertTrue((self.root / "new.md").exists())
        self.leave()
        self.assertEqual(self.draft.read_text(), "Recent work")

    def test_bridge_unsafe(self):
        self.call("bridge", "plan", self.root / "bad", code=2)
        self.plan("--move", "draft.md", "new.md", code=2)
        for target in ("../other.md", ".git/foo.md", "DRAFT.md", "AGENTS.md",
                       "hidden/.env.md", "elsewhere.sh"):
            self.plan("--move", "draft.md", target, "--consumers-reviewed", code=2)
        (self.root / "job.py").write_text("read('draft.md')")
        self.plan("--move", "draft.md", "new.md", "--consumers-reviewed", code=2)
        (self.root / "job.py").unlink()
        (self.root / "link").symlink_to(self.draft)
        self.plan(code=2)
        (self.root / "link").unlink()
        (self.root / "AGENTS.md").write_text("Protected")
        (self.root / "AGENTS.md").chmod(0o444)
        before = tree(self.root)
        self.plan(code=2)
        self.assertEqual(before, tree(self.root))
        self.assertFalse(self.side.exists())

    def test_bridge_unreviewed_files(self):
        plan = self.plan()
        (self.side / "trial/CLAUDE.md").write_text("Use a competing handoff")
        before = tree(self.root)
        self.bridge("apply", "--approve", plan["approval"], code=2)
        self.assertEqual(before, tree(self.root))

    def test_bridge_new_owner(self):
        self.apply()
        (self.root / "HANDOFF.md").write_text("New competing owner")
        self.bridge("check", code=1)
        self.bridge("rollback", code=2)

    def test_bridge_recovery_edit(self):
        plan = self.plan()
        self.interrupt("apply", plan["approval"])
        note = self.root / "STELLINE-HANDOFF.md"
        note.write_text("Human edit after fault.")
        before = tree(self.root)
        self.bridge("recover", code=2)
        self.assertEqual(before, tree(self.root))

    def test_bridge_interrupted_exit(self):
        self.apply("--move", "draft.md", "proof/current.md", "--consumers-reviewed")
        (self.root / "proof/current.md").write_text("Updated after adoption")
        before = tree(self.root)
        undo = self.bridge("rollback")
        self.interrupt("rollback", undo["approval"])
        proposed = self.bridge("recover")
        self.bridge("recover", "--approve", proposed["approval"])
        self.assertEqual(tree(self.root), before)
        self.leave()
        self.assertEqual(self.draft.read_text(), "Updated after adoption")

    def test_shadow_approval_race(self):
        self.retain()
        selected = self.compact("preview")
        self.note.write_text(self.note.read_text().replace("one decimal.", "three decimals."))
        self.compact("save", "--expect", selected["revision"], code=2)
        self.assertFalse(self.shadow.exists())
        self.save()
        self.shadow.write_text(self.shadow.read_text() + "A personal note.")
        self.compact("verify", code=2)
        self.assertTrue(self.shadow.read_text().endswith("A personal note."))

    def interrupt(self, verb, approval):
        # Interrupt exactly after the first project write, leaving the real journal.
        child = """
import os, sys
from pathlib import Path
sys.path.insert(0, sys.argv.pop(1))
import bridge
original = bridge.stelline.replace
def write(path, old, new):
    original(path, old, new)
    if path.parent == Path(sys.argv[2]):
        os._exit(73)
bridge.stelline.replace = write
bridge.cli()
"""
        run = subprocess.run([sys.executable, "-IB", "-c", child, str(SCRIPTS), verb,
                              str(self.root), str(self.side), "--approve", approval],
                             capture_output=True, timeout=10)
        self.assertEqual(run.returncode, 73, run.stderr)

    def test_bridge_interruption(self):
        plan = self.plan()
        before = tree(self.root)
        self.interrupt("apply", plan["approval"])
        self.assertNotEqual(tree(self.root), before)
        status = self.bridge("check", code=1)
        self.assertEqual(status["phase"], "applying")
        self.assertNotIn("reversal", status)
        recovery = self.bridge("recover")
        self.bridge("recover", "--approve", recovery["approval"])
        self.assertEqual(tree(self.root), before)
        self.bridge("apply", "--approve", plan["approval"])
        self.leave()
        self.assertEqual(tree(self.root), before)


    def test_compact_after_bridge(self):
        self.apply("--move", "draft.md", "docs/terms.md", "--consumers-reviewed")
        (self.root / "docs/terms.md").write_text("New price")
        self.pause("docs/terms.md")
        note = self.root / "STELLINE-HANDOFF.md"
        note.write_text(note.read_text() + "\n<!-- icm-retain -->\n"
                        "- Decision [permission]: No release without permission.\n"
                        "<!-- /icm-retain -->\n")
        self.assertIn("No release", self.save()["summary"])
        self.leave()
        self.assertEqual(self.draft.read_text(), "New price")
        result = note.read_text()
        self.assertIn("- Evidence: `draft.md`", result)
        self.assertNotIn("icm-checkpoint", result)
        self.assertNotIn("docs/terms.md", result)
        self.assertIn("No release", result)

    def test_bridge_concurrent(self):
        other = self.base / "Other trial"
        first = self.plan()
        original = self.side
        self.side = other
        second = self.plan("--next", "Different action")
        self.side = original
        self.bridge("apply", "--approve", first["approval"])
        before = tree(self.root)
        self.side = other
        self.bridge("apply", "--approve", second["approval"], code=2)
        self.assertEqual(tree(self.root), before)
        self.side = original
        self.leave()

    def test_bridge_owner_and_manifest(self):
        entry = self.root / "CLAUDE.md"
        entry.write_text("At pause, write to another home.")
        self.plan(code=2)
        entry.unlink()
        plan = self.plan()
        manifest = self.side / "bridge.json"
        body = json.loads(manifest.read_text())
        body["plan"]["names"].append("../escape")
        manifest.write_text(json.dumps(body))
        before = tree(self.root)
        self.bridge("apply", "--approve", plan["approval"], code=2)
        self.assertEqual(tree(self.root), before)

    def test_bridge_edited_owner(self):
        self.apply()
        note = self.root / "STELLINE-HANDOFF.md"
        note.write_text(note.read_text().replace("<!-- /icm-checkpoint -->", "Later edits\n<!-- /icm-checkpoint -->"))
        before = tree(self.root)
        self.bridge("rollback", code=2)
        self.assertEqual(tree(self.root), before)

    def test_bridge_undetected_consumer(self):
        self.apply("--move", "draft.md", "docs/report.md", "--consumers-reviewed")
        (self.root / "later.md").write_text("See [report](docs/report.md)")
        before = tree(self.root)
        self.bridge("rollback", code=2)
        self.assertEqual(tree(self.root), before)

    def test_shadow_markdown(self):
        self.retain()
        preview = self.compact("preview")
        cmd = [sys.executable, "-IB", str(SCRIPTS / "compact.py"), "preview", str(self.root),
               str(self.shadow), "--markdown"]
        rendered = subprocess.run(cmd, capture_output=True, timeout=10)
        self.assertEqual(rendered.returncode, 0, rendered.stderr)
        self.assertEqual(rendered.stdout, preview["summary"].encode())
        self.assertFalse(self.shadow.exists())

    def test_shadow_unknown(self):
        self.core("init")
        self.compact("preview", code=1)
        self.pause()
        p = self.compact("preview")
        self.assertTrue(p["review"])
        (self.root / ".icm-draft-pending").write_text("Interrupted")
        self.compact("preview", code=1)

    def test_shadow_stage(self):
        shutil.copytree(self.fixtures / "museum", self.root, dirs_exist_ok=True)
        self.core("init")
        for stage in ("01_label", "02_print"):
            rev = self.core("check", stage, code=1)["revision"]
            self.core("check", stage, "--expect", rev, "--record", "pass", "--by", "Test")
        self.pause("02_print/output/sheet.md")
        self.save()
        (self.root / "claims/count.md").write_text("Updated source")
        dirty = self.compact("verify", code=1)
        self.assertIn("unchecked: 02_print/output/sheet.md", dirty["risks"])

    def test_bridge_opt_in_status(self):
        status = b" M draft.md\0?? local.py\0R  new.md\0old.md\0"
        cmd = [sys.executable, "-IB", str(SCRIPTS / "bridge.py"), "inspect", str(self.root),
               "--status-stdin"]
        result = subprocess.run(cmd, input=status, capture_output=True, timeout=10)
        self.assertEqual(result.returncode, 0, result.stderr)
        data = json.loads(result.stdout)["reported_git"]
        self.assertEqual(data["working"], ["draft.md"])
        self.assertEqual(data["untracked"], ["local.py"])
        self.assertEqual(data["staged"], ["new.md"])
        self.assertEqual(data["renamed_from"], ["old.md"])
        result = subprocess.run(cmd, input=b"?? ../escape\0", capture_output=True, timeout=10)
        self.assertEqual(result.returncode, 2)


if __name__ == "__main__":
    unittest.main()
