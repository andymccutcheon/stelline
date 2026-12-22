#!/usr/bin/env python3
"""Stelline Bridge: try continuity externally, rehearse an adoption, or apply a reviewed change set."""
import argparse
from contextlib import contextmanager, nullcontext
import difflib
import json
import os
from pathlib import Path
import re
import stat
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parent))
import stelline
from companion import main, outside, project, relative, require, safe_text
from bridge_files import (check_removed_handoff, inspect, payload, reorganize,
                          reported_status, verify_names)

VERSION = "bridge-v1"
ENTRY = stelline.ENTRY
STATE = "bridge.json"


@contextmanager
def creation_mask(mask):
    previous = os.umask(mask)
    try:
        yield previous
    finally:
        os.umask(previous)


def encode(value):
    return json.dumps(value, sort_keys=True, ensure_ascii=False, indent=2) + "\n"


def store(side, state, old=None):
    raw = encode(dict(state, checksum=stelline.token(state)))
    stelline.replace(side / STATE, old, raw)
    return raw


def load(side, root):
    raw = stelline.document(side / STATE)
    require(raw, "Missing external manifest")
    try:
        state = json.loads(raw)
        require(isinstance(state, dict), "Invalid manifest")
        checksum = state.pop("checksum")
        require(checksum == stelline.token(state), "Manifest changed; preserve and inspect recovery files")
        require(state["version"] == VERSION and state["project"] == stelline.token(str(root)),
                "Wrong project or manifest")
        if state["phase"] != "overlay":
            plan = state["plan"]
            names = plan["names"]
            require(isinstance(names, list) and len(names) <= 1000 and ENTRY in names
                    and plan["home"] in names, "Invalid manifest scope")
            verify_names(root, names)
            require(all(n in names and m in names for n, m in plan["moves"].items()),
                    "Invalid move scope")
            require(all(any(n.startswith(d + "/") for n in names) for d in plan["directories"]),
                    "Invalid directory scope")
            require(stelline.digest(stelline.read(side / "PLAN.md")) == state["review"],
                    "Review notes changed; compare against the original plan")
        return raw, state
    except (KeyError, TypeError, AttributeError) as exc:
        raise ValueError("Invalid Bridge manifest") from exc


def compact_diff(before, after):
    chunks = []
    for name in sorted(before):
        a, b = before[name], after[name]
        if a == b:
            continue
        lines = difflib.unified_diff(a[1].splitlines() if a else [],
                                     b[1].splitlines() if b else [],
                                     name if a else "/dev/null", name if b else "/dev/null",
                                     lineterm="", n=2)
        chunks.extend(lines)
    return "\n".join(chunks)


def report(before, after):
    return {"changes": {k: ["absent" if v is None else stelline.digest(v[1].encode())
                            for v in (before[k], after[k])] for k in sorted(before)
                        if before[k] != after[k]}, "diff": compact_diff(before, after)}


def export(folder, snapshot):
    folder.mkdir(mode=0o700)
    for name, row in snapshot.items():
        if row is not None:
            p = relative(folder, name)
            p.parent.mkdir(parents=True, exist_ok=True)
            with p.open("xb") as f:
                f.write(row[1].encode())
            p.chmod(row[0])
    require(capture(folder, snapshot) == snapshot, "Recovery copy mismatch")


def capture(root, paths):
    return {name: payload(root, name) for name in sorted(paths)}


def read_copy(side, subdir, names):
    folder = relative(side, subdir)
    require(folder.is_dir(), "Missing recovery copy")
    allowed = set(names)
    parents = {str(p) for name in names for p in Path(name).parents}
    for item in folder.rglob("*"):
        key = item.relative_to(folder).as_posix()
        require(not item.is_symlink() and key in (parents if item.is_dir() else allowed),
                "Unreviewed entry in " + subdir + "; use a fresh rehearsal")
    return capture(folder, names)


def collect(root, args, inv):
    refs = list(dict.fromkeys(args.file))
    require(len(refs) <= 50 and set(refs) <= set(inv["files"]), "Select inspected evidence files")
    for name in refs:
        require(payload(root, name)[1].strip(), "Empty evidence")
    fields = {"goal": args.goal, "progress": args.progress, "next": args.next,
              "blocker": args.blocker}
    for value in fields.values():
        if value is not None:
            stelline.plain(safe_text(value))
    return refs, fields


def overlay(root, side, inv, refs, fields):
    """A separate reader entry, with no authority to update the project."""
    paths = list(dict.fromkeys(inv["instructions"] + inv["owners"] + refs + inv["work_records"]))
    lines = ["# External continuity trial", "",
             "Read-only. The project's existing instructions and owners remain authoritative.",
             "Use the original project as the root for these paths. Check freshness before resuming.",
             "", "## Operator notes"]
    lines += [f"- {k.title()}: {v or 'Unknown'}" for k, v in fields.items()]
    lines += ["", "## Inspect in the original"] + [f"- `{p}`" for p in paths]
    lines += ["", "## Unresolved"] + ["- " + issue for issue in inv["issues"] + inv["unknown"]]
    lines += ["", "Project revision: " + inv["revision"]]
    content = "\n".join(lines) + "\n"
    require(inspect(root)["revision"] == inv["revision"], "Project changed; inspect again")
    require(not side.exists(), "Choose a new external directory")
    side.mkdir(mode=0o700)
    stelline.replace(side / "OVERLAY.md", None, content)
    store(side, {"phase": "overlay", "version": VERSION, "project": stelline.token(str(root)),
                 "source": inv["revision"], "digest": stelline.digest(content.encode())})
    return {"phase": "overlay", "open": "OVERLAY.md", "files": paths, "issues": inv["issues"],
            "source": inv["revision"], "authority": "Read-only; no new project writer"}


def exercise(trial, home, refs, fields, memory):
    stelline.initialize(trial, home if (trial / home).exists() else None, memory=memory)
    revision = stelline.checkpoint(trial)[-1]["revision"]
    args = argparse.Namespace(**fields, file=refs, expect=revision, by=None, resolved=None, finish=False)
    observed = stelline.handoff(trial, args)
    require(observed["status"] in ("paused", "blocked") and not observed["changed"]
            and not observed["unchecked"], "Cannot rehearse this evidence in isolation")
    return observed


def plan(root, side, args, inv, refs, fields, project_mask):
    require(not inv["issues"], "Resolve inspection issues first or use an external overlay")
    require(not side.exists(), "Choose a new external directory")
    require(refs and fields["goal"] and fields["next"] and fields["progress"],
            "Supply the active --goal, --progress, --next and --file evidence")
    home = args.adopt or stelline.HOME
    stelline.home_path(root, home)
    require((not inv["owners"] or inv["owners"] == [args.adopt]) and
            (not args.adopt or home in inv["files"]), "Confirm the existing owner with --adopt")
    require(not any(s in (stelline.document(relative(root, home)) or "")
                    for s in ("icm-checkpoint", "icm-current", "icm-route:")),
            "Existing managed checkpoint; keep its owner")
    moves = dict(args.move)
    require(len(moves) == len(args.move) and (not moves or args.consumers_reviewed),
            "Use unique sources and confirm external consumers with --consumers-reviewed")
    require(not {home, ENTRY}.intersection(refs) and not {home, ENTRY}.intersection(
        set(moves) | set(moves.values())), "Keep owner, instructions and evidence distinct")
    edits = reorganize(root, inv, moves)
    require(home not in edits, "Checkpoint is also a path consumer; reconcile manually")
    selected = [moves.get(name, name) for name in refs]
    require(not any(Path(name).parent.name.lower() == "output" for name in refs),
            "Checked stage outputs need the full stage; cite a source or use an overlay")
    names = sorted(set(edits) | {ENTRY, home} | set(refs) | set(selected))
    verify_names(root, names)
    before = capture(root, names)
    require(sum(len(row[1].encode()) for row in before.values() if row) <= 1024 * 1024,
            "Keep the reviewed text projection under 1 MiB")
    new_dirs = sorted({p.relative_to(root).as_posix() for key in names
                       for p in relative(root, key).parents if root in p.parents and not p.exists()})
    require(len(names) <= 1000, "Too many path consumers for one rehearsal")
    directory_mode = 0o777 & ~project_mask
    require(not new_dirs or directory_mode & 0o700 == 0o700, "Inaccessible new directory mode")
    base = {"version": VERSION, "project": stelline.token(str(root)), "source": inv["revision"],
            "home": home, "moves": moves, "names": names, "directories": new_dirs,
            "evidence": selected, "directory_mode": directory_mode}
    # Only explicit text material and its path consumers enter the trial.
    with tempfile.TemporaryDirectory(dir=side.parent, prefix=".bridge-") as temp:
        stage = Path(temp)
        export(stage / "before", before)
        trial = stage / "trial"
        export(trial, {**before, **edits})
        with creation_mask(project_mask):
            tested = exercise(trial, home, selected, fields, args.memory)
        after = capture(trial, names)
        check_access(root, before, after, new_dirs)
        # Rehearse the exact live write and reversal against a second projection.
        sandbox = stage / "rehearsal"
        export(sandbox, before)
        transition(sandbox, before, after, [], directory_mode)
        require(stelline.checkpoint(sandbox)[-1] == tested, "Cold resumption did not match")
        reverse = rehearse_undo(root, inv, sandbox, base, before, after)
        transition(sandbox, after, reverse, new_dirs, directory_mode)
        require(capture(sandbox, names) == before, "Rollback rehearsal failed")
        require(inspect(root)["revision"] == inv["revision"], "Source changed during rehearsal")
        approval = stelline.token(base, before, after)
        modes = {d: f"{directory_mode:04o}" for d in new_dirs}
        modes.update({n: f"{row[0]:04o}" for n, row in after.items() if row and before[n] is None})
        result = {"phase": "planned", "approval": approval, "home": home,
                  "new_path_modes": modes,
                  "work_records": inv["work_records"],
                  "moves": moves, "before_owners": inv["owners"], "after": tested,
                  "rollback": "Rehearsed exact reversal of the selected files",
                  "unknown": inv["unknown"], "automation": inv["automation"],
                  "scope": "Selected text only. No project commands or tests ran.", **report(before, after)}
        side.mkdir(mode=0o700)
        for folder in ("before", "trial"):
            os.rename(stage / folder, side / folder)
        stelline.replace(side / "PLAN.md", None, plan_text(result))
        store(side, {"phase": "planned", "version": VERSION, "project": base["project"],
                     "plan": base, "approval": approval, "review": stelline.digest(plan_text(result).encode())})
    return result


def plan_text(result):
    lines = ["# Bridge rehearsal", "", "Original owners: " + (", ".join(result["before_owners"]) or "unknown"),
             "Trial handoff: " + result["home"], "Trial status: " + result["after"]["status"],
             "Project memory: " + result["after"]["memory"],
             result["scope"], result["rollback"], "", "## Before approval",
             "Read the trial as a fresh assistant. Compare it to the existing workflow.",
             "Stop other writers, confirm owners and consumers, and independently check the project.",
             "Retain the private recovery directory (0700) until exit.", ""]
    lines += ["- Still unknown: " + s for s in result["unknown"]]
    lines += ["- Preserve and check separately: " + s for s in result["work_records"] + result["automation"]]
    lines += ["", "## Moves"] + [f"- `{s}` → `{d}`" for s, d in result["moves"].items()]
    lines += ["", "## New project paths and permissions (octal)"]
    lines += [f"- `{path}`: {mode}" for path, mode in result["new_path_modes"].items()]
    lines += ["", "## Exact file changes (see before/ and trial/ for full bytes)"]
    lines += [f"- `{name}`: {a} → {b}" for name, (a, b) in result["changes"].items()]
    lines += ["", "## Diff", "", *("    " + line for line in result["diff"].splitlines()),
              "", "Review ID: " + result["approval"]]
    return "\n".join(lines) + "\n"


def strip_extension(original, installed, now, checkpoint, inverse):
    """Remove only the exact addition, preserving an edited checkpoint as text."""
    require(installed and now and now[0] == installed[0], "Missing owner or changed permissions")
    prior = original[1] if original else ""
    require(installed[1].startswith(prior), "Cannot identify original owner")
    extension = installed[1][len(prior):]
    text = now[1]
    if extension and text.count(extension) == 1:
        require(not checkpoint or text.count(stelline.BEGIN) == text.count(stelline.END) == 1,
                "Multiple checkpoint markers; reconcile manually")
        text = text.replace(extension, "", 1)
    elif checkpoint:
        prefix, body, suffix = stelline.split_note(text)
        require(prefix.startswith(prior), "Original handoff also changed; reconcile manually")
        # Preserve work saved since integration, stripping only the helper envelope.
        content, _, stamp = body.rpartition("\n<!-- icm-snapshot:")
        require(stamp == stelline.digest(content.encode()) + " -->", "Edited checkpoint; preserve and reconcile manually")
        # Keep latest progress, including the evidence list, in a portable form.
        # Drop stale hashes and restore paths only in recognized evidence rows.
        def restore(match):
            name = match[1]
            return f"- Evidence: `{inverse.get(name, name)}`"
        content = re.sub(r"^- Evidence: `([^`\n]+)` [0-9a-f]{64}(?: \(stage\))?$",
                         restore, content, flags=re.M)
        text = prefix + content + "\n" + suffix
    else:
        raise ValueError("Bridge route changed; reconcile manually before exit")
    return [now[0], text] if original is not None or text else None


def post_issues(inv, home):
    issues = [s for s in inv["issues"] if s != "Existing managed route; use its owner"]
    if any(s != home for s in inv["owners"]):
        issues.append("New handoff owner")
    return issues


def rehearse_undo(root, inv, trial, base, before, after):
    # Only selected files are copied. The inverse also needs every other
    # inspected file, both as a possible consumer and as a valid link target.
    unchanged = {n: root / n for n in inv["files"] if n not in before}
    reverse = undo_image(trial, base, before, after, inspect(trial), unchanged=unchanged)
    require(reverse == before, "Move or reference would not round-trip exactly")
    return reverse


def undo_image(root, base, before, after, inv, *, unchanged=None):
    home = base["home"]
    issues = post_issues(inv, home)
    if issues:
        raise ValueError(f"Cannot verify rollback: {'; '.join(issues)}. "
                         "Preserve project and recovery files; reconcile before retrying.")
    require(stelline.route(stelline.document(root / ENTRY)) == home, "Checkpoint owner changed")
    current = capture(root, base["names"])
    undo = dict(current)
    inverse = {v: k for k, v in base["moves"].items()}
    for name in (ENTRY, home):
        undo[name] = strip_extension(before[name], after[name], current[name], name == home, inverse)
    for src in base["moves"]:
        require(current[src] is None, "Original location now occupied")
    if inverse:
        # A remaining handoff is a valid target. Inspect its preserved
        # prose separately so the generated route and evidence aren't rewritten.
        prose = None
        if undo[home]:
            # Ignore only evidence rows valid after the move back. Core
            # already restored its sealed rows. A handwritten path may
            # still name the departing file; leave that for the safety scan.
            surviving = (set(inv["files"]) | set(unchanged or ()) | set(inverse.values())) - set(inverse)
            prose = re.sub(r"^- Evidence: `([^`\n]+)`$",
                           lambda m: "" if m[1] in surviving else m[0], undo[home][1], flags=re.M)
        changes = reorganize(root, inv, inverse, unchanged=unchanged, handoff=(home, prose))
        require(changes.keys() <= undo.keys(), "New path consumer; reconcile before exit")
        undo.update(changes)
    if undo[home] is None:
        check_removed_handoff(root, inv["files"], unchanged or {}, undo, home)
    return undo


def check_access(root, before, after, new_dirs, prune=()):
    """Check the live parents for every creation, replacement and removal."""
    parents = {relative(root, d).parent for d in prune}
    for name, old in before.items():
        new = after[name]
        if new == old:
            continue
        path = relative(root, name)
        if old:
            stelline.writable(path, old[1])
        if new:
            for parent in path.parents:
                if parent == root or parent.exists():
                    break
                directory = parent.relative_to(root).as_posix()
                require(directory in new_dirs, "Restore the original directory and access: " + directory)
            require(new[0] & 0o200, "Read-only migration target")
            if old is None:
                require(new[0] & ~0o666 == 0, "Executable document; move manually")
            else:
                require(new[0] == old[0], "Unexpected permission change")
        parents.add(path.parent)
    for folder in sorted(parents):
        while folder != root and not folder.exists():
            folder = folder.parent
        mode = folder.stat().st_mode
        require(folder.is_dir() and mode & 0o222 and mode & 0o111
                and os.access(folder, os.W_OK | os.X_OK),
                "Need write and search access to directory: " + str(folder.relative_to(root)))


def transition(root, before, after, prune, directory_mode=0o700):
    """Compare each path immediately before writing. Copy before removing any source."""
    require(before.keys() == after.keys(), "Inconsistent recovery scope")
    verify_names(root, before)
    require(capture(root, before) == before, "Touched paths changed; review again")
    changed = [name for name in before if before[name] != after[name]]
    for name in changed:
        if before[name]:
            stelline.writable(root / name, before[name][1])
    for name in sorted(changed, key=lambda k: (after[k] is None, k == ENTRY)):
        p = relative(root, name)
        old, new = before[name], after[name]
        require(payload(root, name) == old, "Concurrent edit; stop and inspect")
        if new is None:
            p.unlink()
        else:
            with creation_mask(0o777 ^ directory_mode):
                p.parent.mkdir(parents=True, exist_ok=True)
            if old is None:
                # Core derives new-file permissions before atomic replacement.
                # Set the final mode there, so a crash never leaves a third image.
                require(new[0] & ~0o666 == 0, "Executable document; move manually")
                with creation_mask(0o777 ^ new[0]):
                    stelline.replace(p, None, new[1])
            else:
                require(new[0] == old[0], "Unexpected permission change")
                stelline.replace(p, old[1], new[1])
            require(payload(root, name) == new, "Copy verification failed")
    require(capture(root, after) == after, "Final content mismatch")
    for name in sorted(prune, key=lambda k: -len(Path(k).parts)):
        folder = relative(root, name)
        # A changed mode is later work. Keep the directory so recovery
        # never recreates it with wider access than the owner intended.
        if not folder.is_dir() or any(folder.iterdir()):
            continue
        mode = stat.S_IMODE(folder.stat().st_mode)
        # Linux propagates setgid from a shared parent on mkdir. Compare
        # the access bits without treating that inheritance as a user edit.
        if folder.parent.stat().st_mode & stat.S_ISGID:
            mode &= ~stat.S_ISGID
        if mode == directory_mode:
            folder.rmdir()


def material(side, state):
    base = state["plan"]
    require(base["project"] == state["project"], "Project binding changed")
    before, after = [read_copy(side, folder, base["names"]) for folder in ("before", "trial")]
    require(stelline.token(base, before, after) == state["approval"], "Plan or recovery files changed")
    return base, before, after


def run_transition(root, side, state, raw, inv, args):
    base, before, after = material(side, state)
    phase, verb = state["phase"], args.verb
    if verb == "check":
        expected = after if phase == "applied" else before
        drift = [n for n in expected if payload(root, n) != expected[n]]
        matches = inv["revision"] == base["source"]
        issues = post_issues(inv, base["home"]) if phase == "applied" else inv["issues"]
        settled = phase == "applied" or (phase in ("planned", "reverted") and matches)
        result = {"phase": phase, "changed": drift, "matches_pre_adoption": matches,
                  "issues": issues, "ok": settled and not drift and not issues}
        if phase == "reverted":
            result["reversal"] = "exact" if result["ok"] else "differences"
        return result
    if verb == "apply":
        require(phase == "planned" and args.approve == state["approval"], "Review the plan before applying")
        require(inv["revision"] == base["source"], "Project changed; make a new rehearsal")
        if base["moves"] or before[base["home"]] is None:
            # Recheck even a plan made by an older Bridge before accepting it.
            rehearse_undo(root, inv, side / "trial", base, before, after)
        start, finish, prune, target = before, after, [], "applied"
    elif verb == "rollback":
        require(phase == "applied", "No completed adoption to reverse")
        start = capture(root, base["names"])
        finish = undo_image(root, base, before, after, inv)
        prune, target = base["directories"], "reverted"
    else:
        require(phase in ("applying", "reverting"), "No interrupted operation")
        journal = state["journal"]
        start = capture(root, base["names"])
        finish = journal["start"]
        require(set(start) == set(finish) == set(journal["finish"]) and
                all(start[k] in (finish[k], journal["finish"][k]) for k in start),
                "Intervening edits; preserve the journal and reconcile manually")
        prune = base["directories"] if phase == "applying" else []
        target = "planned" if phase == "applying" else "applied"

    check_access(root, start, finish, base["directories"], prune)
    if verb != "apply":
        approval = stelline.token(verb, raw, inv["revision"], start, finish)
        if not args.approve:
            return {"phase": phase, "action": verb, "approval": approval, **report(start, finish)}
        require(args.approve == approval, "Exit or recovery changed; preview again")
    require(inspect(root)["revision"] == inv["revision"] and stelline.document(side / STATE) == raw,
            "Concurrent change; inspect again")
    if verb != "recover":
        state["phase"] = "applying" if verb == "apply" else "reverting"
        state["journal"] = {"start": start, "finish": finish}
        raw = store(side, state, raw)
    # Older plans created all new directories with owner-only access.
    transition(root, start, finish, prune, base.get("directory_mode", 0o700))
    if target == "applied":
        require(stelline.checkpoint(root)[-1]["home"] == base["home"], "Cold start failed; inspect recovery")
    state["phase"] = target
    state.pop("journal", None)
    store(side, state, raw)
    return {"phase": target, "verified": True, "changed": sorted(report(start, finish)["changes"])}


def cli():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    sub = parser.add_subparsers(dest="verb", required=True)
    for verb in ("inspect", "overlay", "plan", "check", "apply", "rollback", "recover"):
        p = sub.add_parser(verb, allow_abbrev=False)
        p.add_argument("root")
        if verb != "inspect":
            p.add_argument("side", help="Private directory outside the project")
        else:
            p.add_argument("--status-stdin", action="store_true",
                           help="Also classify an explicitly supplied Git status --porcelain=v1 -z")
        if verb in ("overlay", "plan"):
            for field in ("goal", "progress", "blocker", "next"):
                p.add_argument("--" + field)
            p.add_argument("--file", action="append", default=[])
        if verb == "plan":
            p.add_argument("--adopt", help="Explicitly confirmed existing handoff")
            p.add_argument("--memory", choices=("automatic", "manual"),
                           help="Memory after approved adoption (default: automatic)")
            p.add_argument("--move", nargs=2, metavar=("OLD", "NEW"), action="append", default=[])
            p.add_argument("--consumers-reviewed", action="store_true")
        if verb in ("apply", "rollback", "recover"):
            p.add_argument("--approve", required=verb == "apply", metavar="REVIEW_ID")
    args = parser.parse_args()
    with creation_mask(0o077) as project_mask:
        return dispatch(args, project_mask)


def dispatch(args, project_mask):
    root = project(args.root)
    if args.verb == "inspect":
        result = inspect(root)
        if args.status_stdin:
            result["reported_git"] = reported_status(root, sys.stdin.buffer.read(stelline.LIMIT + 1))
        return result
    side = outside(root, args.side)
    if args.verb in ("overlay", "plan"):
        inv = inspect(root)
        refs, fields = collect(root, args, inv)
        if args.verb == "overlay":
            return overlay(root, side, inv, refs, fields)
        return plan(root, side, args, inv, refs, fields, project_mask)
    writing = bool(getattr(args, "approve", None))
    require(side.is_dir(), "Select the original private trial directory")
    with stelline.locked(root) if writing else nullcontext(), stelline.locked(side) if writing else nullcontext():
        raw, state = load(side, root)
        inv = inspect(root)
        if state["phase"] == "overlay":
            require(args.verb == "check", "An overlay is read-only")
            return {"phase": "overlay", "ok": inv["revision"] == state["source"]
                    and stelline.digest(stelline.read(side / "OVERLAY.md")) == state["digest"]}
        return run_transition(root, side, state, raw, inv, args)


if __name__ == "__main__":
    sys.exit(main(cli))
