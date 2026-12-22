#!/usr/bin/env python3
"""Stelline Compaction: preview, save or verify a portable Markdown summary."""
import argparse
from contextlib import nullcontext
import os
from pathlib import Path
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import stelline
from companion import main, outside, project, relative, require, safe_text

# The optional block belongs outside Core's replaceable checkpoint. Nothing
# else in the surrounding note or a transcript is harvested automatically.
BEGIN, END = "<!-- icm-retain -->", "<!-- /icm-retain -->"
ITEM = re.compile(r"- (Decision|Constraint|Failure|Question|Context|Supersede) "
                  r"\[([a-zA-Z0-9_.-]{1,64})\]: (.+)")
SEAL = "\n<!-- icm-shadow:v1 "


def facts(source, explicit):
    if not explicit and BEGIN not in source and END not in source:
        return {}, {}
    if not explicit:
        require(source.count(BEGIN) == source.count(END) == 1 and source.index(BEGIN) < source.index(END),
                "Damaged retention block")
        source = source.split(BEGIN)[1].split(END)[0]
    records, retired = {}, {}
    for line in source.splitlines():
        if not line.strip() or line.startswith("# "):
            continue
        m = ITEM.fullmatch(line)
        require(m, "Use typed retention bullets; unclassified text needs review")
        kind, key, value = m.groups()
        require(stelline.plain(safe_text(value)) == value, "Use exact single-line wording")
        if kind == "Supersede":
            require(key not in retired and key != value, "Conflicting supersession")
            retired[key] = value
        else:
            require(key not in records, "Duplicate fact ID; resolve the conflict")
            records[key] = (kind, line)
    require(len(records) <= 500, "Narrow the session notes")
    for key, new in retired.items():
        require(key in records and new in records and records[key][0] == records[new][0],
                "Supersession needs both the original and a replacement of the same kind")
        visited = set()
        while key in retired:
            require(key not in visited, "Supersession cycle")
            visited.add(key)
            key = retired[key]
    return records, retired


def sealed_body(old):
    body, mark, seal = old.rpartition(SEAL)
    require(mark and body.startswith("# Resume\n") and seal == stelline.digest(body.encode()) + " -->\n",
            "Edited or unrelated output; preserve it and review separately")
    return body


def check_prior(old, records, retired, risks):
    if not old:
        return
    for line in sealed_body(old).splitlines():
        m = ITEM.fullmatch(line)
        if not m or m[1] == "Context":
            continue
        kind, key, value = m.groups()
        if kind == "Supersede":
            valid = retired.get(key) == value
        else:
            valid = records.get(key) == (kind, line)
        if not valid:
            risks.append(f"Missing or rewritten {kind} [{key}]; keep the original and supersede by ID")


def render(root, args, previous):
    # Check the selected paths before Core fingerprints any evidence.
    name = stelline.route(stelline.document(relative(root, stelline.ENTRY)))
    require(name, "No Core checkpoint route; inspect existing ownership first")
    source = stelline.document(relative(root, name))
    for key in re.findall(r"^- Evidence: `([^`\n]+)`", stelline.split_note(source)[1], re.M):
        relative(root, key)
    _, note, prefix, suffix, state = stelline.checkpoint(root)
    require(note == source and name == state["home"], "Checkpoint changed; preview again")
    body = stelline.split_note(note)[1]
    fields = {}
    for key, value in re.findall(r"^- (Goal|Progress|Blocker|Next|State|Resolved|Checked by): (.+)$", body, re.M):
        require(key not in fields, "Ambiguous checkpoint; reconcile duplicate fields")
        fields[key] = stelline.plain(safe_text(value))
    require({"Goal", "Progress", "Next", "Blocker", "State"} <= fields.keys(),
            "Incomplete checkpoint; review the original")
    require(BEGIN not in body and END not in body, "Put retained notes outside the checkpoint")
    records, retired = facts(prefix + "\n" + suffix, False)
    refs = list(state["files"])
    if args.notes:
        require(not records and args.notes not in refs[:2], "Choose one retention source")
        notes = stelline.read(relative(root, args.notes)).decode("utf-8")
        records, retired = facts(notes, True)
        if args.notes not in refs:
            refs.append(args.notes)
    for name in refs:
        relative(root, name)
    risks = []
    check_prior(previous, records, retired, risks)
    if state["status"] not in ("paused", "finished", "blocked"):
        risks.append("Checkpoint is " + state["status"] + "; reconcile before relying on it")
    if state["drafts"]:
        risks.append("Unresolved handoff draft")
    for key in ("changed", "unchecked"):
        risks.extend(f"{key}: {name}" for name in state[key])
    if len(state["files"]) <= 2:
        risks.append("No supporting evidence selected at pause")
    current = stelline.snapshot(root, refs)
    for name, sha in current.items():
        if not sha or sha == stelline.digest(b""):
            risks.append("Missing or empty: " + name)
    stages = {}
    for name in state["tracked"]:
        try:
            item = stelline.evaluate(root, relative(root, name).parent.parent)
            stages[name] = item["revision"]
            if item["drafts"]:
                risks.append("Unresolved review draft: " + name)
        except (ValueError, OSError):
            risks.append("Unreadable stage: " + name)

    pinned, omit = set(args.pin), set(args.omit)
    optional = {k for k, (kind, _) in records.items() if kind == "Context" and k not in retired}
    require(not pinned & omit and (pinned | omit) <= optional,
            "Only active Context IDs can be pinned or omitted; use Supersede for decisions")
    kept = [k for k in records if k not in retired and k not in optional - pinned]
    excluded = {k: "superseded by " + v for k, v in retired.items()}
    excluded.update({k: "operator omitted" for k in omit})
    fingerprint = stelline.token("shadow-v1", state["revision"], current, stages)

    def output(ids):
        lines = ["# Resume", "", "Historical context only. Check current files and permissions before acting.",
                 "", "## Current work", "- State: " + state["status"]]
        for field in ("Goal", "Progress", "Checked by", "Resolved", "Blocker", "Next"):
            if field in fields:
                lines.append(f"- {field}: {fields[field]}")
        if ids or retired:
            lines += ["", "## Retained session facts"]
            lines += [records[k][1] for k in ids]
            lines += [f"- Supersede [{k}]: {v}" for k, v in retired.items()]
        lines += ["", "## Verify from the project root"] + [f"- `{name}`" for name in refs]
        lines += ["", "Source revision: " + fingerprint]
        if risks:
            lines += ["", "## Hold for review"] + ["- " + r for r in risks]
        content = "\n".join(lines) + "\n"
        return content + SEAL + stelline.digest(content.encode()) + " -->\n"

    size = len(output(kept).encode())
    if size > args.budget:
        risks.append("Required material exceeds the UTF-8 byte budget; expand it or narrow scope")
    for key in records:
        if key in optional - pinned - omit:
            cost = len((records[key][1] + "\n").encode())
            if not kept and not retired:
                cost += len("\n## Retained session facts\n".encode())
            if size + cost <= args.budget:
                kept.append(key)
                size += cost
            else:
                excluded[key] = "budget"
    summary = output(kept)
    return {"ok": not risks, "summary": summary, "bytes": len(summary.encode()), "budget": args.budget,
            "retained": kept, "referenced": refs, "excluded": excluded, "risks": risks,
            "coverage": "Explicit checkpoint and typed facts only. Unrecorded chat is unknown.",
            "review": (["No typed facts supplied; check the session for decisions and constraints."]
                       if not records else []),
            "revision": stelline.token(summary, previous, args.budget, sorted(pinned), sorted(omit))}


def cli():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("verb", choices=["preview", "save", "verify"])
    parser.add_argument("root")
    parser.add_argument("output", nargs="?", help="External Markdown shadow, also checked for prior facts")
    parser.add_argument("--notes", help="Project-relative file of curated retention bullets")
    parser.add_argument("--budget", type=int, default=6000, help="Maximum UTF-8 bytes, default 6000")
    parser.add_argument("--pin", action="append", default=[], metavar="ID")
    parser.add_argument("--omit", action="append", default=[], metavar="ID")
    parser.add_argument("--expect", help="Exact preview revision required by save")
    parser.add_argument("--markdown", action="store_true", help="Print only the exact preview bytes")
    args = parser.parse_args()
    root = project(args.root)
    target = outside(root, args.output) if args.output else None
    writing = args.verb == "save"
    require(not args.markdown or args.verb == "preview", "Use --markdown only with preview")
    require(writing == (args.expect is not None) and (args.verb == "preview" or target),
            "Save requires an external output and --expect; verify requires the output")
    require(not target or target.suffix == ".md", "Use a separate .md file")
    require(0 < args.budget <= stelline.LIMIT, "Use a positive budget up to 4 MiB")
    # Match Bridge lock order: project first, then the external location.
    with stelline.locked(root) if writing else nullcontext(), \
            stelline.locked(target.parent) if writing else nullcontext():
        old = stelline.document(target) if target else None
        if old is not None:
            sealed_body(old)
        report = render(root, args, old)
        if args.markdown:
            sys.stdout.buffer.write(report["summary"].encode())
            sys.exit(int(not report["ok"]))
        if writing:
            require(report["ok"] and args.expect == report["revision"], "Unsafe or changed; preview again")
            require(render(root, args, old) == report, "Concurrent change; preview again")
            mask = os.umask(0o077)
            try:
                stelline.replace(target, old, report["summary"])
            finally:
                os.umask(mask)
            report["saved"] = True
        if args.verb == "verify":
            same = old == report["summary"]
            report["ok"] = report["ok"] and same
            report["matches"] = same
            if not same:
                report["risks"].append("Shadow missing or different; reconcile sources, options and selection")
        return report


if __name__ == "__main__":
    sys.exit(main(cli))
