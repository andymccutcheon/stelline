#!/usr/bin/env python3
"""Offline growth and continuity benchmark. Only writes in a new temporary directory."""
import argparse
import json
from pathlib import Path
import statistics
import subprocess
import sys
import tempfile
import time

KIT = Path(__file__).resolve().parents[1]


def run(script, *args):
    result = subprocess.run([sys.executable, "-IB", str(KIT / "scripts" / (script + ".py")),
                             *map(str, args)], cwd=KIT, capture_output=True, timeout=30)
    if result.returncode:
        if result.stderr:
            raise RuntimeError(result.stderr.decode())
        report = json.loads(result.stdout)
        raise RuntimeError(report.get("error") or report.get("risks") or "Review required")
    return json.loads(result.stdout)


def fixture(root, count):
    """225 facts: 87 mandatory, 61 optional, 77 retired. Grow only unrelated work."""
    root.mkdir()
    run("stelline", "init", root)
    proof = root / "label.md"
    proof.write_text("Count pairs.\n")
    rows = ["- Decision [display]: Count pairs because the census counted nests.",
            "- Recall [display]: display", "- Needs [display]: rounding",
            "- Failure [rounding]: Rounding too early changed the total.",
            "- Recall [rounding]: survey",
            "- Decision [spent]: The one review was used. No repeats.",
            "- Protect [spent]: always", "- Recall [spent]: survey",
            "- Question [dissent]: The curator disputes the year. Ask before printing."]
    for n in range(9):
        rows.append(f"- Constraint [room-{n}]: No external release for gallery {n}.")
    for n in range(3):
        rows.extend([f"- Question [survey-{n}]: Which rate applies to survey {n}?",
                     f"- Recall [survey-{n}]: survey"])
    for n in range(61):
        rows.append(f"- Context [layout-{n}]: Gallery layout sample {n}.")
    for n in range(77):
        rows.extend([f"- Decision [historic-{n}]: Earlier draft {n}.",
                     f"- Supersede [historic-{n}]: " + (f"historic-{n+1}" if n < 76 else "display")])
    for n in range(count - 154):
        room = n % 9
        text = (f"- Decision [survey-format-{n}]: Gallery {room} chose the printed field sheet because "
                "the display table was difficult to compare with the field notes. The team tried a "
                "separate table and a single wide column. In the smaller gallery the first version "
                "was easier to read. The field sheet preserves both totals and the reason for "
                "the difference, with a reference back to the original observation.")
        if n % 2 == 0:
            text += " Layout approval did not include external release."
        rows.extend([text, f"- Recall [survey-format-{n}]: survey"])
        if n % 2 == 0:
            rows.append(f"- Covered [survey-format-{n}]: room-{room}")
    note = root / "STELLINE-HANDOFF.md"
    note.write_text(note.read_text() + "\n<!-- icm-retain -->\n" + "\n".join(rows) +
                    "\n<!-- /icm-retain -->\n")
    revision = run("stelline", "handoff", root, "--file", proof.name)["revision"]
    run("stelline", "handoff", root, "--expect", revision, "--goal", "Review label",
        "--progress", "Checked count", "--blocker", "Curator pending", "--next", "Ask curator",
        "--file", proof.name, "--focus", "display")


def require(value, message):
    if not value:
        raise RuntimeError(message)


def measure(root, count, samples):
    fixture(root, count)
    baseline = run("compact", "preview", root, "--essentials", "--budget", 4194304)
    working = run("compact", "preview", root, "--working", "--window", 8192)
    expected = {"display", "rounding", "spent", "dissent"} | {f"room-{n}" for n in range(9)}
    require(set(working["retained"]) == expected, "Incorrect working set")
    require(len(working["retained"]) + len(working["excluded"]) == count, "Incomplete accounting")
    require("Earlier draft" not in working["summary"], "Superseded decision leaked")
    require("No repeats." in working["summary"], "Lost a spent permission")
    require(len(working["covered"]) == (count - 154 + 1) // 2, "Missing historical coverage")
    lookup = run("compact", "history", root, "--id", "survey-format-0", "--current")
    require("referenced" not in lookup and "Layout approval" in str(lookup["rows"]), "Failed narrow lookup")
    require(run("compact", "history", root, "--id", "historic-0")["effective"] == "display", "Lost history")
    other = run("compact", "preview", root, "--working", "--scope", "survey", "--budget", 4194304)
    require(set(baseline["retained"]) - {"display"} <= set(other["retained"]), "Topic recall failed")
    timings = []
    for _ in range(samples):
        start = time.perf_counter()
        brief = run("compact", "preview", root, "--working", "--window", 8192, "--brief")
        timings.append((time.perf_counter() - start) * 1000)
        require(brief["summary"] == working["summary"], "Unstable projection")
    return dict(records=count, essentials_bytes=baseline["bytes"], working_bytes=working["bytes"],
                reduction_percent=round(100 * (1 - working["bytes"] / baseline["bytes"]), 2),
                median_ms=round(statistics.median(timings), 1),
                p95_ms=round(sorted(timings)[(95 * samples - 1) // 100], 1))


def cycle(root, cycles):
    output = root.parent / "review.md"
    previous = "display"
    for n in range(cycles):
        revision = run("stelline", "handoff", root, "--file", "label.md")["revision"]
        key = f"edition-{n}"
        run("stelline", "handoff", root, "--auto", "--expect", revision, "--goal", "Review label",
            "--progress", f"Checked edition {n}", "--blocker", "Curator pending", "--next", "Ask curator",
            "--file", "label.md", "--focus", "display",
            "--retain", f"Decision [{key}]: Edition {n} uses pairs.",
            "--retain", f"Recall [{key}]: display", "--retain", f"Needs [{key}]: rounding",
            "--retain", f"Supersede [{previous}]: {key}")
        options = (root, output, "--working", "--window", 8192)
        preview = run("compact", "preview", *options)
        run("compact", "save", *options, "--expect", preview["revision"])
        result = run("compact", "verify", *options)
        require(result["matches"] and previous not in result["retained"] and
                {key, "spent", "dissent", "rounding"} <= set(result["retained"]) and
                "No repeats." in result["summary"], "Lost continuity on cycle " + str(n))
        previous = key


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--samples", type=int, default=5)
    parser.add_argument("--cycles", type=int, default=3)
    args = parser.parse_args()
    require(1 <= args.samples <= 100 and 0 <= args.cycles <= 1000, "Invalid benchmark size")
    with tempfile.TemporaryDirectory() as tmp:
        base = Path(tmp).resolve()
        sizes = [measure(base / str(n), n, args.samples) for n in (225, 500, 5000)]
        require(all(row["reduction_percent"] >= 75 for row in sizes), "Missed reduction target")
        require(sizes[-1]["working_bytes"] <= 1.10 * sizes[1]["working_bytes"], "History growth leaked")
        cycle(base / "225", args.cycles)
        print(json.dumps(dict(ok=True, samples=args.samples, cycles=args.cycles, results=sizes), indent=2))


if __name__ == "__main__":
    main()
