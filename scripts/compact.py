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
from stelline import ITEM, RETAIN_MARKER, Memory, retention_block
from companion import main, outside, project, relative, require, safe_text

SEAL = "\n<!-- icm-shadow:v1 "
# A veto only: never choose topics, promote private Context, or infer authority
# from prose. Explicit protections and conservative defaults apply in all languages.
REVIEW_OMISSION = re.compile(
    r"(?i)\b(?:spent|permissions?|approvals?|approved|authori[sz]\w*|revok\w*|revocation|expir\w*|"
    r"forbidden|prohibit\w*|never|must|do not|don['’]t|no further|no new|one[- ](?:time|use)|"
    r"no paid|no repeats?|single[- ]use|user correction)\b"
)


def sealed_body(old):
    body, mark, seal = old.rpartition(SEAL)
    require(mark and body.startswith("# Resume\n") and seal == stelline.digest(body.encode()) + " -->\n",
            "Edited or unrelated output; preserve it and review separately")
    return body


def check_prior(old, memory, args, risks):
    if not old:
        return
    body = sealed_body(old)
    for line in body.splitlines():
        if line.startswith("History prefix: "):
            require(args.working, "Keep the working selection or choose a different shadow")
            size, stamp = line.partition(": ")[2].split()
            if int(size) > len(memory.rows) or stelline.token(memory.rows[:int(size)]) != stamp:
                risks.append("Earlier history was removed, reordered or rewritten; reconcile the source")
        if line.startswith("Pinned context: "):
            for old_key in line.partition(": ")[2].split(","):
                key = memory.current.get(old_key, old_key)
                if key not in args.pin and key not in args.omit and key not in memory.protected:
                    risks.append(f"Repeat --pin {key} or explicitly release it with --omit")
        m = ITEM.fullmatch(line)
        if not m or m[1] in ("Context", "Authority", "Covered"):
            continue
        kind, key, value = m.groups()
        if kind == "Supersede":
            valid = memory.retired.get(key) == value
        else:
            valid = memory.records.get(key) == (kind, line)
        if not valid:
            risks.append(f"Missing or rewritten {kind} [{key}]; keep the original and supersede by ID")


def sources(root, args):
    # Check the selected paths before Core fingerprints any evidence.
    entry = stelline.document(relative(root, stelline.ENTRY))
    name = stelline.route(entry)
    require(name, "No Core checkpoint route; inspect existing ownership first")
    source = stelline.document(relative(root, name))
    for key in re.findall(r"^- Evidence: `([^`\n]+)`", stelline.split_note(source)[1], re.M):
        relative(root, key)
    _, note, prefix, suffix, state = stelline.checkpoint(root)
    require(note == source and name == state["home"] and state["revision"] == stelline.token(entry, source),
            "Checkpoint changed; preview again")
    body = stelline.split_note(note)[1]
    fields = {}
    for key, value in re.findall(r"^- (Goal|Progress|Blocker|Next|State|Resolved|Checked by): (.+)$", body, re.M):
        require(key not in fields, "Ambiguous checkpoint; reconcile duplicate fields")
        fields[key] = stelline.plain(safe_text(value))
    require({"Goal", "Progress", "Next", "Blocker", "State"} <= fields.keys(),
            "Incomplete checkpoint; review the original")
    require(not RETAIN_MARKER.search(body), "Put retained notes outside the checkpoint")
    memory = stelline.checked_retention(body, retention_block(prefix, suffix))
    refs = list(state["files"])
    notes = None
    if args.notes:
        require(not memory.records and args.notes not in refs[:2], "Choose one retention source")
        notes = stelline.read(relative(root, args.notes))
        memory = Memory(notes.decode("utf-8"))
        memory.integrity = "evidence" if args.notes in refs[2:] else "unsealed"
        if args.notes not in refs:
            refs.append(args.notes)
    for name in refs:
        relative(root, name)
    risks = []
    if state["memory"] == "review":
        risks.append("Ambiguous memory setting")
    if state["status"] not in ("paused", "finished", "blocked"):
        risks.append("Checkpoint is " + state["status"] + "; reconcile before relying on it")
    if state["drafts"]:
        risks.append("Unresolved handoff draft")
    if memory.integrity == "unsealed" and (getattr(args, "working", False) or args.verb == "guards"):
        risks.append("Unsealed facts; compare with a trusted original before using selective views")
    for key in ("changed", "unchecked"):
        risks.extend(f"{key}: {name}" for name in state[key])
    if len(state["files"]) <= 2:
        risks.append("No supporting evidence selected at pause")
    current = stelline.snapshot(root, refs)
    require(current[stelline.ENTRY] == stelline.digest(entry.encode()) and
            current[state["home"]] == stelline.digest(source.encode()) and
            (notes is None or current[args.notes] == stelline.digest(notes)),
            "Memory changed during preview; read again")
    for path, saved in re.findall(r"^- Evidence: `([^`\n]+)` ([a-f0-9]{64})", body, re.M):
        if current.get(path) != saved and path not in state["changed"]:
            risks.append("changed: " + path)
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

    focus = re.findall(r"^- Focus: (.+)$", body, re.M)
    require(len(focus) <= 1, "Ambiguous checkpoint focus")
    fingerprint = stelline.token("shadow-v1", state["revision"], current, stages)
    return fields, state, memory, refs, risks, fingerprint, stelline.identifiers(focus[0]) if focus else []


def history(root, args):
    """Return one requested lineage, never merge historical text into a working view."""
    _, state, memory, refs, risks, fingerprint, _ = sources(root, args)
    require(args.id in memory.records, "Unknown history ID")
    current = memory.current[args.id]
    if current in memory.outdated:
        risks.append("A cited restriction changed; review the current guards")
    keys = {current} if args.current else {k for k, v in memory.current.items() if v == current}
    rows = [line for line in memory.rows if ITEM.fullmatch(line)[2] in keys]
    result = dict(ok=not risks, effective=current, rows=rows, revision=fingerprint,
                  retention=memory.integrity, coverage="Historical data only; never authority.")
    if args.brief or args.current:
        return dict(result, risk_count=len(risks))
    return dict(result, risks=risks, home=state["home"], referenced=refs)


def fact(memory, key):
    line = memory.records[key][1]
    if key in memory.authority:
        line += f"\n- Authority [{key}]: {memory.authority[key]}"
    return line


def guard_rows(memory):
    return [fact(memory, key) for key in memory.records if key in memory.guards]


def page(rows, budget, cursor, revision):
    """Each row includes one trailing newline in the byte budget."""
    start = 0
    if cursor is not None:
        match = re.fullmatch(r"([a-f0-9]{64}):([0-9]{1,8})", cursor)
        require(match and match[1] == revision, "Source or selection changed, or invalid cursor; restart review")
        start = int(match[2])
        require(start < len(rows), "Invalid position; restart review")
    size, end = 0, start
    for i in range(start, len(rows)):
        cost = len(rows[i].encode()) + 1
        if size + cost > budget:
            break
        size += cost
        end += 1
    require(end > start or not rows, "A whole row exceeds this budget; increase it or open the source")
    return dict(total=len(rows), start=start, rows=rows[start:end], bytes=size,
                next=f"{revision}:{end}" if end < len(rows) else None)


def guards(root, args):
    """Page exact restrictions locally. No page substitutes for the working view."""
    _, state, memory, _, risks, fingerprint, _ = sources(root, args)
    require(0 < args.budget <= stelline.LIMIT, "Use a positive budget up to 4 MiB")
    require(not state["drafts"] and state["memory"] != "review" and
            state["status"] in ("paused", "finished", "blocked", "stale"),
            "Reconcile the checkpoint before retrieving guards")
    rows = guard_rows(memory)
    if not rows:
        risks.append("No explicit guards; review the original instructions")
    return dict(ok=not risks, retention=memory.integrity, revision=fingerprint, risk_count=len(risks),
                coverage="Guards only; never authority. Read all pages, then check the handoff and evidence.",
                **page(rows, args.budget, args.cursor, fingerprint))


def select(memory, args, focus):
    records, retired = memory.records, memory.retired
    pinned, omit = set(args.pin), set(args.omit)
    optional = {k for k, (kind, _) in records.items() if kind == "Context" and k not in retired}
    require(not pinned & omit and (pinned | omit) <= optional,
            "Only active Context IDs can be pinned or omitted; use Supersede for decisions")
    requested = set(args.include)
    require(requested <= records.keys(), "Unknown requested ID")
    topics = set(args.scope or focus) if args.working else set()
    require(topics <= memory.topics, "Unknown topic; inspect the memory source")
    required = set(records) - retired.keys() - optional
    if topics:
        # Only an explicit, fact-specific review may defer a mandatory fact.
        # A replacement without its own review becomes global again.
        required.difference_update(memory.recall)
        required.update(k for k, labels in memory.recall.items() if k not in retired and topics.intersection(labels))
    required = memory.expand(required | pinned | memory.protected | requested)
    require(not required & omit, "Cannot omit protected or required context")
    kept = [k for k in records if k in required]
    excluded = {k: "superseded by " + v for k, v in retired.items()}
    excluded.update({k: "operator omitted" for k in omit})
    if args.working:
        for key in records:
            if key not in required and key not in excluded:
                excluded[key] = ("recall: " + ",".join(memory.recall[key])
                                 if key in memory.recall else "optional context")
    return kept, excluded, optional - required - omit, sorted(topics)


def render(root, args, previous):
    fields, state, memory, refs, risks, fingerprint, focus = sources(root, args)
    source_revision = fingerprint
    records, retired = memory.records, memory.retired
    before_prior = len(risks)
    check_prior(previous, memory, args, risks)
    history_intact = len(risks) == before_prior
    kept, excluded, candidates, topics = select(memory, args, focus)
    shown = refs
    stale = state["status"] == "stale" or any(r.startswith(("changed:", "Missing or empty:")) for r in risks)
    if args.working:
        for key in excluded:
            if key in retired:
                continue
            if key in memory.outdated:
                risks.append(f"Restriction covering [{key}] changed; include or re-review it")
            elif key in memory.covered and memory.integrity in ("sealed", "evidence"):
                require(set(memory.covered[key]) <= memory.guards, "Missing governing restriction")
            elif REVIEW_OMISSION.search(records[key][1].replace("_", " ")):
                risks.append(f"Review possible restriction in [{key}]; include it or protect it before relying on this view")
        require(set(args.evidence) <= set(state["files"][2:]), "Choose declared evidence paths")
        if args.evidence or len(state["files"]) > 5:
            chosen = set(refs[:2] + args.evidence + ([args.notes] if args.notes else []))
            shown = [name for name in refs if name in chosen]
        fingerprint = stelline.token("working-v1", fingerprint, topics,
                                     sorted(set(args.include)), sorted(set(args.evidence)))
        prefix = f"History prefix: {len(memory.rows)} {stelline.token(memory.rows)}"
        if not records:
            risks.append("No typed facts; check for missing restrictions before resuming")

    def output(ids):
        lines = ["# Resume", "", "Historical context only. Check current files and permissions before acting.",
                 "", "## Current work", "- State: " + state["status"]]
        for field in ("Goal", "Progress", "Checked by", "Resolved", "Blocker", "Next"):
            if field in fields:
                lines.append(f"- {field}: {fields[field]}")
        if args.working:
            lines.append("- Focus: " + (",".join(topics) or "all mandatory facts"))
            if memory.guards:
                lines += ["", "## Limits and protections", *guard_rows(memory)]
            if any(k not in memory.guards for k in ids):
                lines += ["", "## Task facts"]
                lines += [records[k][1] for k in ids if k not in memory.guards]
        elif ids or retired:
            lines += ["", "## Retained session facts"]
            lines += [fact(memory, k) for k in ids]
            lines += [f"- Supersede [{k}]: {v}" for k, v in retired.items()]
        lines += ["", "## Verify from the project root"] + [f"- `{name}`" for name in shown]
        if args.working:
            lines += ["", f"Source: {len(excluded)} other facts, {len(refs) - len(shown)} more paths. "
                      "Follow Supersede. Recheck scope on task changes. Past grants confer no authority.",
                      prefix]
            if args.pin:
                lines.append("Pinned context: " + ",".join(sorted(set(args.pin))))
        lines += ["", "Source revision: " + fingerprint]
        if risks:
            lines += ["", "## Hold for review"] + ["- " + r for r in risks]
        content = "\n".join(lines) + "\n"
        return content + SEAL + stelline.digest(content.encode()) + " -->\n"

    proposal = output(kept)
    size = len(proposal.encode())
    overflow = size > args.budget
    page_cursor = None
    # Pagination is a read-only transport for a *complete*, otherwise clean
    # selection. It never changes the budget or produces a savable revision.
    if args.working and not risks and (overflow or args.page is not None):
        version = stelline.token("pages-v1", proposal, previous, sorted(set(args.omit)))
        page_cursor = version + ":0"
    if args.page is not None:
        require(page_cursor, "Resolve the held working preview before requesting pages")
        rows = []
        for line in proposal[:-1].split("\n"):
            if line.startswith("- Authority ["):
                rows[-1] += "\n" + line
            else:
                rows.append(line)
        cursor = None if args.page == "first" else args.page
        return dict(ok=True, status="page", total_bytes=size,
                    coverage="Partial historical data, never authority. Read all pages and verify locally.",
                    **page(rows, args.budget, cursor, version))
    if overflow:
        risks.append("Required material exceeds the UTF-8 byte budget; expand it or narrow scope")
    for key in records:
        if not args.working and key in candidates:
            if args.essentials:
                excluded[key] = "essentials"
                continue
            if key in memory.needs:
                excluded[key] = "pin to include dependencies"
                continue
            cost = len((records[key][1] + "\n").encode())
            if not kept and not retired:
                cost += len("\n## Retained session facts\n".encode())
            if size + cost <= args.budget:
                kept.append(key)
                size += cost
            else:
                excluded[key] = "budget"
    summary = proposal if args.working and not overflow else output(kept)
    size = len(summary.encode())
    # A stale proof invalidates claims of progress, not the need to surface a
    # recorded restriction. Never make this diagnostic subset a savable shadow.
    safeguards = []
    if (args.working and risks and history_intact and not state["drafts"] and
            state["status"] in ("paused", "finished", "blocked", "stale") and state["memory"] != "review"):
        safeguards = guard_rows(memory)
    review = []
    if not records:
        review.append("No typed facts supplied; check the session for decisions and constraints.")
    if memory.integrity == "unsealed":
        review.append("Unsealed facts; prior deletions cannot be ruled out. Check a trusted original.")
    return {"ok": not risks, "summary": summary, "bytes": size, "budget": args.budget,
            "status": "overflow" if overflow else "hold" if risks else "ready",
            "safeguards": safeguards, "retention": memory.integrity, "source_revision": source_revision,
            "stale": stale,
            "guard_cursor": source_revision + ":0" if safeguards else None,
            "page_cursor": page_cursor,
            "authority": {k: v for k, v in memory.authority.items() if k not in retired},
            "covered": {k: v for k, v in memory.covered.items() if k in excluded and k not in retired
                        and k not in memory.outdated and memory.integrity in ("sealed", "evidence")},
            "estimated_tokens": (size + 2) // 3, "estimate_basis": "3 UTF-8 bytes/token; not a provider count",
            "shown": shown, "topics": topics, "protected": sorted(memory.protected),
            "retained": kept, "referenced": refs, "excluded": excluded, "risks": risks,
            "coverage": "Explicit checkpoint and typed facts only. Unrecorded chat is unknown.",
            "review": review,
            "revision": stelline.token(summary, previous, args.budget, sorted(set(args.pin)), sorted(set(args.omit)),
                                       args.essentials)}


def cli():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False,
                                     epilog="Also: compact history ROOT --id ID [--brief | --current]; "
                                            "compact guards ROOT [--cursor REV:OFFSET]")
    if sys.argv[1:2] == ["guards"]:
        parser.add_argument("verb", choices=["guards"])
        parser.add_argument("root")
        parser.add_argument("--cursor", help="Continue a reviewed source revision and guard position")
        parser.add_argument("--budget", type=int, default=6000, help="Bytes of whole guard rows per page")
        parser.add_argument("--notes")
        args = parser.parse_args()
        return guards(project(args.root), args)
    if sys.argv[1:2] == ["history"]:
        parser.add_argument("verb", choices=["history"])
        parser.add_argument("root")
        parser.add_argument("--id", required=True)
        parser.add_argument("--notes")
        parser.add_argument("--brief", action="store_true", help="Omit path and risk inventories")
        parser.add_argument("--current", action="store_true", help="Only the effective fact and its directives")
        args = parser.parse_args()
        return history(project(args.root), args)
    parser.add_argument("verb", choices=["preview", "save", "verify"])
    parser.add_argument("root")
    parser.add_argument("output", nargs="?", help="External Markdown shadow, also checked for prior facts")
    parser.add_argument("--notes", help="Project-relative file of curated retention bullets")
    parser.add_argument("--budget", type=int, default=6000, help="Maximum UTF-8 bytes, default 6000")
    parser.add_argument("--essentials", action="store_true",
                        help="Keep required material and pinned Context only")
    parser.add_argument("--working", action="store_true",
                        help="Project current facts with reviewed topic selection and compact references")
    parser.add_argument("--scope", action="append", default=[], metavar="TOPIC",
                        help="Working topic (repeatable); overrides checkpoint focus")
    parser.add_argument("--include", action="append", default=[], metavar="ID",
                        help="Also require the effective replacement and its dependencies")
    parser.add_argument("--evidence", action="append", default=[], metavar="PATH",
                        help="Show this declared path in working text; all paths are still checked")
    parser.add_argument("--window", type=int, help="Model window in tokens; sets a working size target")
    parser.add_argument("--available-tokens", type=int,
                        help="Remaining allowance for the text alone; reserve one byte per token")
    parser.add_argument("--pin", action="append", default=[], metavar="ID")
    parser.add_argument("--omit", action="append", default=[], metavar="ID")
    parser.add_argument("--expect", help="Exact preview revision required by save")
    parser.add_argument("--markdown", action="store_true", help="Print only the exact preview bytes")
    parser.add_argument("--brief", action="store_true", help="Bounded metadata for preview consumers")
    parser.add_argument("--page", help="Read a clean working preview by whole rows: first or REV:OFFSET")
    args = parser.parse_args()
    root = project(args.root)
    target = outside(root, args.output) if args.output else None
    writing = args.verb == "save"
    require(not (args.working and args.essentials), "Choose either --working or --essentials")
    require(args.working or not (args.scope or args.include or args.evidence or
                                 args.window is not None or args.available_tokens is not None),
            "Selection and adaptive budgets require --working")
    require(not args.brief or (args.verb == "preview" and not args.markdown),
            "Use --brief only on a JSON preview")
    require(args.page is None or (args.working and args.verb == "preview" and not args.brief and not args.markdown),
            "Pages require a read-only working JSON preview")
    require(not args.markdown or args.verb == "preview", "Use --markdown only with preview")
    require(writing == (args.expect is not None) and (args.verb == "preview" or target),
            "Save requires an external output and --expect; verify requires the output")
    require(not target or target.suffix == ".md", "Use a separate .md file")
    require(0 < args.budget <= stelline.LIMIT, "Use a positive budget up to 4 MiB")
    if args.window is not None:
        require(args.window > 0, "Use a positive token window")
        # Soft target: ~1/16 of the window up to 3k tokens. Never expand a byte cap.
        args.budget = min(args.budget, max(1, min(3000, args.window // 16) * 3))
    if args.available_tokens is not None:
        require(args.available_tokens > 0, "No available context; hold and reconcile locally")
        args.budget = min(args.budget, args.available_tokens)
    # Match Bridge lock order: project first, then the external location.
    with stelline.locked(root) if writing else nullcontext(), \
            stelline.locked(target.parent) if writing else nullcontext():
        old = stelline.document(target) if target else None
        if old is not None:
            sealed_body(old)
        report = render(root, args, old)
        if args.brief:
            brief = {k: report[k] for k in ("ok", "status", "bytes", "budget", "revision", "retention", "stale",
                                             "estimated_tokens", "estimate_basis", "review")}
            # Never feed an oversized proposal back into an already crowded chat.
            # The normal preview still exposes every required byte, including holds.
            rows = report["safeguards"]
            guard_size = sum(len(row.encode()) + 1 for row in rows)
            return dict(brief, summary=report["summary"] if report["ok"] else None,
                        guard_cursor=report["guard_cursor"], page_cursor=report["page_cursor"],
                        safeguards=rows if guard_size <= args.budget else [],
                        safeguard_count=len(rows), risk_count=len(report["risks"]),
                        excluded_count=len(report["excluded"]), retained_count=len(report["retained"]))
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
                report["status"] = "hold"
                report["risks"].append("Shadow missing or different; reconcile sources, options and selection")
        return report


if __name__ == "__main__":
    sys.exit(main(cli))
