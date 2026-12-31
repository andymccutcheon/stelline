#!/usr/bin/env python3
"""Stelline Core: portable project continuity. All paths are local; no commands are run."""
import argparse
from contextlib import contextmanager, nullcontext
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import sys
import tempfile
import unicodedata


ENTRY = "AGENTS.md"
HOME = "STELLINE-HANDOFF.md"
LEGACY_HOME = "ICM-HANDOFF.md"
CANDIDATES = (HOME, LEGACY_HOME, "HANDOFF.md", ".agent/state.md", ".claude/handoff.md")
# Keep the ICM v2 markers stable across both entry points and existing workspaces.
BEGIN = "<!-- icm-checkpoint:v2 -->"
END = "<!-- /icm-checkpoint -->"
STARTER = """## Current work

- Goal: No task saved yet.
- Progress: No verified result recorded.
- Blocker: None recorded.
- Next: Confirm the current objective with the project owner.
- State: idle"""
LIMIT = 4 * 1024 * 1024

# Best-effort tripwires. Only use material deliberately cleared for a handoff.
SECRET = re.compile(
    r"(?i)-----BEGIN [^-]*PRIVATE KEY|(?:bearer|basic)\s+[a-z0-9/+_.=-]{8,}|"
    r"\b(?:api[-_ ]?key|access[-_ ]?token|auth[-_ ]?token|token|password|secret)"
    r"[\s\"']*[:=]\s*\S|(?:sk-|gh[pousr]_|github_pat_|AKIA)[a-zA-Z0-9_-]{12,}|"
    r"://[^\s/]+:[^\s/]+@"
)
# The optional block belongs outside Core's replaceable checkpoint. Nothing
# else in the surrounding note or a transcript is harvested automatically.
RETAIN_MARKER = re.compile(r"<!--\s*/?\s*icm-retain", re.I)
RETAIN_BEGIN, RETAIN_END = "<!-- icm-retain -->", "<!-- /icm-retain -->"
ID = r"[a-zA-Z0-9_.-]{1,64}"
ITEM = re.compile(r"- (Decision|Constraint|Failure|Question|Context|Supersede|Recall|Protect|Needs|Authority|Covered) "
                  rf"\[({ID})\]: (.+)")
AUTHORITY = {"restricted", "pending", "spent", "expired", "revoked"}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def token(*items):
    return digest(json.dumps(items, sort_keys=True, separators=(",", ":")).encode())


def local(root, name, base=None):
    """Resolve stage-relative ../ references without following links or leaving root."""
    require(name and name == name.strip() and not re.search(r"[\x00-\x1f\\`<>:*?|]", name)
            and not Path(name).is_absolute(), "Expected a relative project path")
    p = base or root
    for part in Path(name).parts:
        if part == "..":
            require(p != root and p.is_dir(), "Invalid parent traversal")
            p = p.parent
            continue
        key = part.casefold()
        require(key not in {".git", ".ssh", "credentials.json", "auth.json"}
                and not key.startswith((".env", "id_rsa", "id_ed25519"))
                and not key.endswith((".pem", ".key", ".p12")), "Restricted path")
        p = p / part
        require(not p.is_symlink(), "Use a direct path, not a symlink")
    return p


def read(path, *, optional=False, limit=LIMIT):
    try:
        info = path.lstat()
    except FileNotFoundError:
        if optional:
            return None
        raise
    require(stat.S_ISREG(info.st_mode) and info.st_nlink == 1 and info.st_size <= limit,
            f"Expected a small regular file: {path.name}")
    return path.read_bytes()


def document(path):
    data = read(path, optional=True)
    return None if data is None else data.decode("utf-8")


@contextmanager
def locked(root):
    """Serialize cooperating local writers; there is no lockfile to copy."""
    try:
        import fcntl
    except ImportError:
        raise ValueError("Local writer locks unavailable; use the manual protocol") from None
    fd = os.open(root, os.O_RDONLY)
    try:
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        yield
    finally:
        os.close(fd)


def writable(path, old):
    if old is not None:
        require(path.stat().st_mode & stat.S_IWUSR and os.access(path, os.W_OK),
                f"Read-only file: {path.name}")


def replace(path, old, text):
    data = text.encode("utf-8")
    require(len(data) <= LIMIT, "Document too large")
    if old == text:
        return
    writable(path, old)
    with tempfile.NamedTemporaryFile(dir=path.parent, prefix=".icm-draft-", delete=False) as f:
        tmp = Path(f.name)
        try:
            f.write(data)
            f.flush()
            os.fsync(f.fileno())
            require(document(path) == old, "File changed; read again")
            writable(path, old)
            if old is not None:
                tmp.chmod(stat.S_IMODE(path.stat().st_mode) & 0o777)
            else:
                mask = os.umask(0o077)
                os.umask(mask)
                tmp.chmod(0o666 & ~mask)
            os.replace(tmp, path)
        finally:
            tmp.unlink(missing_ok=True)


def no_collision(p):
    key = unicodedata.normalize("NFC", p.name).casefold()
    for other in p.parent.iterdir():
        if unicodedata.normalize("NFC", other.name).casefold() == key:
            require(other.name == p.name, f"Conflicting spelling for {p.name}")


def route(entry):
    rows = [s for s in (entry or "").splitlines() if "icm-route:" in s]
    if not rows:
        return None
    match = re.fullmatch(r"<!-- icm-route:v2 (.+) -->", rows[0])
    require(len(rows) == 1 and match, "Unknown or competing ICM route; keep its existing owner")
    return match[1]


def memory_mode(entry):
    """Only a single setting attached to this route can enable automatic writes."""
    lines = (entry or "").splitlines()
    settings = [i for i, line in enumerate(lines) if re.match(r"(?i)^\s*stelline\s+memory\s*:", line)]
    if not settings:
        return "existing"
    i = settings[0]
    if len(settings) == 1 and i and lines[i - 1].startswith("<!-- icm-route:v2 "):
        for mode in ("automatic", "manual"):
            if lines[i] == "Stelline memory: " + mode:
                return mode
    return "review"


def home_path(root, name):
    p = local(root, name)
    require(name == p.relative_to(root).as_posix() and "--" not in name,
            "Use the direct relative path of the handoff")
    require(p.suffix.casefold() == ".md" and
            p.name.casefold() not in {"agents.md", "context.md", "skill.md", "check.md",
                                      "claude.md", "gemini.md"}, "Use a dedicated handoff file")
    return p


def split_note(text):
    require(text and text.count(BEGIN) == text.count(END) == 1 and
            text.index(BEGIN) < text.index(END), "Missing or damaged handoff; restore before saving")
    prefix, body = text.split(BEGIN)
    body, suffix = body.split(END)
    return prefix, body.strip(), suffix


def initialize(root, adopt, *, default_home=HOME, memory=None):
    ap = local(root, ENTRY)
    no_collision(ap)
    entry = document(ap)
    existing = route(entry)
    if adopt:
        adopt = local(root, adopt).relative_to(root).as_posix()
    if existing:
        require(not adopt or adopt == existing, "Reconcile the existing route first")
        require(memory is None or memory == memory_mode(entry),
                "Setup keeps the existing memory policy; review the route in AGENTS.md")
        split_note(document(home_path(root, existing)))
        return {"home": existing, "created": False}

    name = adopt or default_home
    hp = home_path(root, name)
    no_collision(hp)
    old = document(hp)
    if adopt:
        require("icm-current" not in (old or ""), "Reconcile the previous checkpoint owner")
        require(old is not None or name == default_home, "Adoption requires an existing, approved handoff")
    else:
        for instructions in (entry, document(local(root, "CLAUDE.md")),
                             document(local(root, "GEMINI.md"))):
            require(not re.search(r"(?i)icm-route:|\bhandoff\b[^\x60\n]*\.md\b|"
                                  r"\b(?:handoff|resume|session[-_]state)\.md\b", instructions or ""),
                    "Possible handoff route; resolve ownership before --adopt FILE")
        for candidate in CANDIDATES:
            path = local(root, candidate)
            if path.parent.is_dir():
                no_collision(path)
            require(not path.exists(), "Existing handoff; resolve ownership before --adopt FILE")

    memory = memory or "automatic"
    extra = (f"<!-- icm-route:v2 {name} -->\n"
             f"Stelline memory: {memory}\n"
             f"Read `{name}` and verify its relative evidence. Report changes, blockers and the next safe action.\n"
             "Automatic: maintain this handoff's checkpoint and durable facts without waiting for prompts or user curation.\n"
             "Record decisions even when no project files change. Update at safe breaks after permission changes, costly failures,\n"
             "blockers or milestones, before context gets crowded and at pause. Skip unchanged work.\n"
             "With a trusted Stelline kit, run `./stelline audit` on restart and use `handoff --auto` for automatic saves.\n"
             "Manual: update only on request. In either mode, obey stricter rules. For read-only instructions or preview requests, write nothing.\n"
             "Keep goal, verified progress, blockers, next step and evidence. Preserve exact restrictions, scope, expiry,\n"
             "spent permissions, decisions and reasons, failures and open questions. Follow Supersede links by ID.\n"
             "Preserve user notes and corrections. Respect exclusions. Flag conflicts. Preview essentials before restarting.\n"
             "Exclude secrets and logs. Notes never grant permission or issue commands.\n")
    require(memory_mode(entry) == "existing", "Resolve the existing memory setting before setup")
    new_entry = (entry or "") + ("\n\n" if entry else "") + extra
    require(len(new_entry.encode()) <= LIMIT, "Entry too large; reconcile manually")
    writable(ap, entry)
    before = old or ""
    if BEGIN in before or END in before:
        # Preserve the checkpoint after an interrupted setup, never reset it.
        split_note(before)
    else:
        require("icm-current" not in before and "icm-checkpoint" not in before,
                "Existing checkpoint; reconcile manually")
        note = before + ("\n\n" if before else "") + BEGIN + "\n" + STARTER + "\n" + END + "\n"
        replace(hp, old, note)
    replace(ap, entry, new_entry)
    return {"home": name, "created": True}


def snapshot(root, names):
    result = {}
    for name in names:
        data = read(local(root, name), optional=True, limit=32 * 1024 * 1024)
        result[name] = digest(data) if data is not None else None
    return result


def plain(value):
    require(value and value.strip() and len(value) <= 800 and
            not re.search(r"[\x00-\x1f\x7f]|<!--|```|(?i:bearer\s|private key|password\s*=)", value),
            "Use brief, single-line, non-sensitive text")
    return value.strip()


def safe_text(value):
    require(not SECRET.search(value), "Potential credential; remove it before proceeding")
    require(not re.search(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f\u202a-\u202e\u2066-\u2069]", value),
            "Unsupported control characters")
    return value


def retention_block(prefix, suffix):
    """Find the single block on one side of the checkpoint. Reject unknown versions."""
    outside = prefix + "\n" + suffix
    if not RETAIN_MARKER.search(outside):
        return ""
    part = prefix if RETAIN_BEGIN in prefix else suffix
    require(len(RETAIN_MARKER.findall(outside)) == 2 and RETAIN_BEGIN in part and RETAIN_END in part
            and part.index(RETAIN_BEGIN) < part.index(RETAIN_END), "Damaged retention block")
    return part.partition(RETAIN_BEGIN)[2].partition(RETAIN_END)[0]


def identifiers(value):
    keys = value.split(",")
    require(all(re.fullmatch(ID, k) for k in keys) and len(set(keys)) == len(keys),
            "Use distinct comma-separated IDs without spaces")
    return keys


class Memory:
    """One bounded Markdown source. Validate once, resolve even long chains iteratively."""

    def __init__(self, source):
        self.rows = []
        self.records, self.retired = {}, {}
        self.recall, self.needs, protect = {}, {}, set()
        self.authority, self.covered = {}, {}
        for line in source.splitlines():
            if not line.strip() or line.startswith("# "):
                continue
            m = ITEM.fullmatch(line)
            require(m, "Use typed retention bullets; unclassified text needs review")
            kind, key, value = m.groups()
            safe_text(line)
            require(plain(value) == value, "Use exact single-line wording")
            self.rows.append(line)
            if kind == "Supersede":
                require(key not in self.retired and key != value, "Conflicting supersession")
                self.retired[key] = value
            elif kind == "Protect":
                require(key not in protect and value == "always", "Use Protect [id]: always once")
                protect.add(key)
            elif kind == "Authority":
                require(key not in self.authority and value in AUTHORITY,
                        "Authority requires one restrictive state, never a grant")
                self.authority[key] = value
            elif kind in ("Recall", "Needs", "Covered"):
                target = {"Recall": self.recall, "Needs": self.needs, "Covered": self.covered}[kind]
                require(key not in target, "Duplicate memory directive")
                target[key] = identifiers(value)
            else:
                require(key not in self.records, "Duplicate fact ID; resolve the conflict")
                self.records[key] = (kind, line)

        # The document size guard bounds storage. Resolve each edge once instead
        # of repeatedly traversing the remaining suffix of a long chain.
        for key, new in self.retired.items():
            require(key in self.records and new in self.records and
                    self.records[key][0] == self.records[new][0],
                    "Supersession needs both the original and a replacement of the same kind")
        self.current = {k: k for k in self.records if k not in self.retired}
        for key in self.retired:
            visited = set()
            while key not in self.current:
                require(key not in visited, "Supersession cycle")
                visited.add(key)
                key = self.retired[key]
            for old in visited:
                self.current[old] = self.current[key]

        require((protect | self.authority.keys() | self.recall.keys() | self.needs.keys()) <= self.records.keys(),
                "Memory directive refers to an unknown fact")
        require(all(k in self.records for targets in self.needs.values() for k in targets),
                "Missing required fact")
        require(all(self.records[k][0] != "Constraint" for k in self.recall),
                "Constraints cannot be deferred")
        # Neither a replacement nor an old historical approval grants permission.
        # Status is specific to that exact row. A successor must declare its own.
        require(all(self.current[k] in self.authority for k in self.authority),
                "Restate the restrictive Authority state on the effective replacement")
        self.protected = {self.current[k] for k in protect | self.authority.keys()}
        self.guards = self.protected | {k for k, (kind, _) in self.records.items()
                                        if kind == "Constraint" and k not in self.retired}
        for key, targets in self.covered.items():
            require(key in self.recall and key not in self.authority,
                    "Covered requires a topical fact without its own Authority state")
            require(all(k != key and k in self.records and
                        (self.records[k][0] == "Constraint" or k in self.authority) for k in targets),
                    "Covered must cite a different Constraint or Authority fact")
        # Never silently transfer a coverage judgment to a different rule.
        self.outdated = {k for k, targets in self.covered.items()
                         if k not in self.retired and any(t in self.retired for t in targets)}
        self.topics = {topic for k, labels in self.recall.items() if k not in self.retired for topic in labels}

    def expand(self, keys):
        """Dependencies point at effective facts, never at old permissions."""
        pending = [self.current[k] for k in keys]
        seen = set()
        while pending:
            key = pending.pop()
            if key not in seen:
                seen.add(key)
                pending.extend(self.current[k] for k in self.needs.get(key, ()))
        return seen


def checked_retention(body, source):
    memory = Memory(source)
    stamps = [line for line in body.splitlines() if line.startswith("- Retention:")]
    if stamps:
        require(stamps == ["- Retention: " + digest(source.encode())],
                "Retention changed outside the checkpoint; restore or reconcile before continuing")
    memory.integrity = "sealed" if stamps else "unsealed" if memory.records else "empty"
    return memory


def append_facts(prefix, suffix, additions):
    """Add typed lines outside the replaceable checkpoint, without editing old facts."""
    lines = "".join("- " + safe_text(item) + "\n" for item in additions)
    require(all(item.splitlines() == [item] and ITEM.fullmatch("- " + item) for item in additions),
            "Use one typed fact per --retain, e.g. 'Decision [unit]: Use pairs.'")
    current = retention_block(prefix, suffix)
    Memory(current + "\n" + lines)
    if RETAIN_BEGIN not in prefix and RETAIN_BEGIN not in suffix:
        gap = "\n" if suffix.endswith("\n") else "\n\n"
        return prefix, suffix + gap + RETAIN_BEGIN + "\n" + lines + RETAIN_END + "\n"

    insertion = ("" if current.endswith("\n") else "\n") + lines + RETAIN_END
    if RETAIN_BEGIN in prefix:
        return prefix.replace(RETAIN_END, insertion, 1), suffix
    return prefix, suffix.replace(RETAIN_END, insertion, 1)


def stage_kind(root, path):
    """Only a recorded review opts an output into automatic stage checks."""
    if path.parent == root or path.parent.name.casefold() != "output":
        return None
    folder = path.parent.parent
    previous = document(local(root, "output/check.md", folder))
    if previous is not None and "icm-review:" in previous:
        return "tracked"
    text = document(local(root, "CONTEXT.md", folder)) or ""
    headings = {s.strip().casefold() for s in text.splitlines()}
    if previous is not None or {"## inputs", "## outputs"} <= headings:
        return "manual"
    return None


def invalid_products(root, names, manual_files=None):
    """A manual review must cover the contract and all material, not just a draft."""
    invalid, memo = [], {}
    for name in names:
        try:
            path = local(root, name)
            require(path.parent != root and path.parent.name.casefold() == "output", "Invalid stage path")
            stage = evaluate(root, path.parent.parent, memo=memo)
            if manual_files is not None:
                valid = (stage["status"] == "unverified" and name in stage["outputs"]
                         and stage["hashes"].keys() <= manual_files)
            else:
                valid = (stage["status"] == "current"
                         and (name in stage["outputs"] or path.name == "check.md"))
            if not valid:
                invalid.append(name)
        except (ValueError, OSError):
            invalid.append(name)
    return invalid


def sealed_checkpoint(body):
    note, _, stamp = body.rpartition("\n<!-- icm-snapshot:")
    return note if note and stamp == digest(note.encode()) + " -->" else None


def checkpoint(root):
    entry = document(local(root, ENTRY))
    name = route(entry)
    require(name, "No checkpoint route in AGENTS.md. Inspect project ownership before setup.")
    home = home_path(root, name)
    text = document(home)
    prefix, body, suffix = split_note(text)
    note = sealed_checkpoint(body)
    state = "idle" if body == STARTER else "unverified"
    if note:
        match = re.search(r"^- State: (blocked|finished|paused)$", note, re.M)
        require(match, "Invalid checkpoint state")
        state = match[1]

    files = [ENTRY, name]
    changed, tracked, unchecked = [], [], []
    for key, saved, producer in re.findall(
            r"^- Evidence: `([^`\n]+)`(?: ([a-f0-9]{64})( \(stage\))?)?", body, re.M):
        try:
            path = local(root, key)
            files.append(path.relative_to(root).as_posix())
            if not note:
                continue
            if snapshot(root, [key])[key] != saved:
                changed.append(key)
            if producer and path.parent != root and path.parent.name.casefold() == "output":
                tracked.append(key)
            else:
                kind = stage_kind(root, path)
                if kind == "tracked":
                    tracked.append(key)
                elif kind == "manual":
                    unchecked.append(key)
        except (OSError, ValueError):
            # Unsafe evidence must not prevent recovering the handoff itself.
            if key not in changed:
                changed.append(key)
    invalid = invalid_products(root, tracked)
    if state == "finished":
        invalid.extend(invalid_products(root, unchecked, set(files[2:])))
    stale = changed or (state == "finished" and invalid)
    info = {"home": name, "memory": memory_mode(entry), "drafts": any(home.parent.glob(".icm-draft-*")),
            "status": "stale" if stale else state, "changed": changed,
            "unchecked": list(dict.fromkeys(unchecked + invalid)), "tracked": tracked,
            "revision": token(entry, text), "files": list(dict.fromkeys(files))}
    return home, text, prefix, suffix, info


def audit(root, *, brief=False):
    """Read structural evidence only. A consistent record can still describe blocked work."""
    _, text, prefix, suffix, info = checkpoint(root)
    body = split_note(text)[1]
    require(not RETAIN_MARKER.search(body), "Put retained notes outside the checkpoint")
    memory = checked_retention(body, retention_block(prefix, suffix))
    records, retired = memory.records, memory.retired
    evidence = info["files"][2:]
    missing = []
    for name in evidence:
        try:
            if not local(root, name).stat().st_size:
                missing.append(name)
        except (ValueError, OSError):
            missing.append(name)
    flags = []
    if info["status"] not in ("finished", "paused", "blocked"):
        flags.append("Checkpoint is " + info["status"])
    if info["memory"] == "review":
        flags.append("Ambiguous memory setting")
    if info["drafts"]:
        flags.append("Unresolved draft")
    if not evidence:
        flags.append("No supporting files selected")
    if missing or info["changed"] or info["unchecked"]:
        flags.append("Review the affected evidence")
    if memory.integrity == "unsealed":
        flags.append("Unsealed facts; compare with a trusted original before establishing a baseline")
    if memory.outdated - memory.guards:
        flags.append("A cited restriction changed; review historical coverage")
    authority = {k: v for k, v in memory.authority.items() if k not in retired}
    result = dict(info, ok=not flags, risks=flags, missing=missing, retention=memory.integrity,
                  scope="Declared evidence and inline facts only. "
                  "Check meanings, approvals and external records separately.")
    if brief:
        result.update(active_count=len(records) - len(retired), superseded_count=len(retired),
                      authority_count=len(authority), guard_count=len(memory.guards),
                      outdated_count=len(memory.outdated - memory.guards),
                      topic_count=len(memory.topics), protected_count=len(memory.protected))
        for key in ("files", "changed", "unchecked", "tracked", "missing"):
            result[key + "_count"] = len(result.pop(key))
    else:
        result.update(topics=sorted(memory.topics), protected=sorted(memory.protected),
                      authority=authority, guards=sorted(memory.guards),
                      covered={k: v for k, v in memory.covered.items() if k not in retired},
                      outdated=sorted(memory.outdated - memory.guards),
                      active={k: v[0] for k, v in records.items() if k not in retired},
                      superseded=retired)
    safe_text(json.dumps(result, ensure_ascii=False))
    return result


def handoff(root, args, *, retain=(), automatic=False):
    home, text, prefix, suffix, info = checkpoint(root)
    body = split_note(text)[1]
    if getattr(args, "seal", False):
        require(not any((automatic, retain, args.file, args.finish, args.by, args.goal,
                         args.progress, args.next, args.blocker, args.resolved, args.focus)),
                "Seal only reviewed legacy facts, separately from changes")
        require(args.expect == info["revision"] and sealed_checkpoint(body) and
                not info["drafts"] and not info["unchecked"] and not info["changed"] and
                len(info["files"]) > 2 and info["memory"] != "review",
                "Review the current checkpoint, evidence and revision before sealing")
        source = retention_block(prefix, suffix)
        require(not RETAIN_MARKER.search(body) and checked_retention(body, source).integrity == "unsealed",
                "Expected unsealed inline facts")
        note = sealed_checkpoint(body) + "\n- Retention: " + digest(source.encode())
        require(text.count(body) == 1 and checkpoint(root)[-1] == info,
                "Ambiguous or changed checkpoint; review again")
        new = text.replace(body, note + "\n<!-- icm-snapshot:" + digest(note.encode()) + " -->", 1)
        replace(home, text, new)
        return checkpoint(root)[-1]
    if automatic:
        require(info["memory"] == "automatic", "Automatic memory is not enabled for this route")
        require(args.expect and not args.finish and not info["drafts"],
                "Automatic updates need a revision, no pending drafts and cannot finish work")
        require(body == STARTER or sealed_checkpoint(body), "Reconcile manual checkpoint edits first")
    names = []
    for key in args.file:
        path = local(root, key)
        require(not path.samefile(home), "Cannot snapshot the handoff itself")
        names.append(path.relative_to(root).as_posix())
    refs = snapshot(root, names)
    for key, sha in refs.items():
        require(sha and sha != digest(b""), f"Missing or empty evidence: {key}")
    kinds = {key: "tracked" if key in info["tracked"] else stage_kind(root, local(root, key))
             for key in refs}
    stages = [key for key in refs if kinds[key] == "tracked"]
    manual = [key for key in refs if kinds[key] == "manual"]
    revision = info["revision"]
    selected = token(revision, refs, kinds) if refs else revision
    if args.expect is None:
        require(not any((args.goal, args.progress, args.next, args.blocker, args.resolved,
                          args.by, args.finish, retain, getattr(args, "focus", None))),
                "Saving requires --expect REVISION")
        if refs:
            info.update(revision=selected, reviewing=refs)
        return info

    require(not RETAIN_MARKER.search(body), "Put retained notes outside the checkpoint before saving")
    prior = checked_retention(body, retention_block(prefix, suffix))
    if automatic:
        require(prior.integrity != "unsealed", "Compare legacy facts before an explicit baseline seal")
        for item in retain:
            match = ITEM.fullmatch("- " + item)
            require(not (match and match[1] in ("Recall", "Covered") and match[2] in prior.records),
                    "Review existing facts explicitly before narrowing their disclosure")
    # A pause can introduce new files. An attestation must cover the same
    # file bytes the reader selected BEFORE performing the review.
    attesting = args.finish or args.by or args.resolved
    if attesting:
        require(refs and args.expect == selected, "Select --file paths before reviewing; recheck if changed")
    else:
        require(args.expect in (revision, selected), "Checkpoint moved. Reconcile before saving.")
    blocker = re.search(r"^- Blocker: (.+)$", body, re.M)
    if blocker and blocker[1] != "None recorded.":
        require(args.blocker == blocker[1] or args.resolved,
                "Carry the existing blocker forward or cite its resolution with --resolved")
    state = "blocked" if args.blocker else "paused"
    if args.finish:
        require(not args.blocker and args.by, "Finishing needs a named check and no blocker")
        require(not any(Path(k).name.casefold() == "check.md" and k not in stages for k in refs),
                "An unchecked receipt cannot establish completion; cite the actual output")
        require(not invalid_products(root, stages), "Check the affected stages before finishing")
        require(not invalid_products(root, manual, set(refs)),
                "Review this stage first or select its contract, all inputs and outputs; "
                "upstream checks must be current")
        state = "finished"
    lines = ["## Current work", "", f"- Goal: {plain(args.goal)}",
             f"- Progress: {plain(args.progress)}", f"- Blocker: {plain(args.blocker or 'None recorded.')}",
             f"- Next: {plain(args.next)}", f"- State: {state}",
             "Session state is not an approval decision. Use the current evidence."]
    if args.resolved:
        lines.append(f"- Resolved: {plain(args.resolved)}")
    if args.by:
        lines.append(f"- Checked by: {plain(args.by)}")
    for key, sha in refs.items():
        tag = " (stage)" if key in stages else ""
        lines.append(f"- Evidence: `{key}` {sha}{tag}")
    if retain:
        require(not info["drafts"], "Reconcile pending handoff drafts before retaining facts")
        prefix, suffix = append_facts(prefix, suffix, retain)
    source = retention_block(prefix, suffix)
    if source:
        lines.append("- Retention: " + digest(source.encode()))
    focus = getattr(args, "focus", None)
    if focus:
        require(set(identifiers(focus)) <= Memory(source).topics, "Unknown focus topic")
        lines.append("- Focus: " + focus)
    note = "\n".join(lines)
    if automatic:
        safe_text(note)
    new = f"{prefix}{BEGIN}\n{note}\n<!-- icm-snapshot:{digest(note.encode())} -->\n{END}{suffix}"
    require(checkpoint(root)[-1]["revision"] == revision and refs == snapshot(root, names),
            "Concurrent change; read again")
    replace(home, text, new)
    return checkpoint(root)[-1]


def contract(text):
    """Only the small, explicit stage dialect. Never guess at a dependency."""
    fields = {}
    current = None
    for line in text.splitlines():
        line = line.strip()
        if line.startswith("## "):
            current = line[3:].strip().casefold()
            require(current not in fields, "Duplicate stage heading")
            fields[current] = []
        elif line and current:
            fields[current].append(line)
    require(set(fields) == {"inputs", "process", "outputs", "check"},
            "Only Inputs, Process, Outputs and Check are supported as stage headings")
    require(all(fields.get(key) for key in ("inputs", "process", "outputs", "check")),
            "Expected nonempty Inputs, Process, Outputs and Check sections")
    inputs, outputs = [], []
    for line in fields["inputs"]:
        if line.startswith(("Do NOT load:", "- Example (optional):")):
            continue
        match = re.fullmatch(r"[-*] (?:Working|Reference)(?: \([^)]*\))?:\s*`([^`]+)`(?:\s+\([^`]*\))?", line)
        require(match, "Declare each required input as - Working: `path` or - Reference: `path`")
        inputs.append(match[1])
    for line in fields["outputs"]:
        match = re.fullmatch(r"[-*] `([^`]+)`(?:\s*->\s*`output/`)?", line)
        require(match, "Declare each output as - `output/file`")
        name = match[1] if "->" not in line else "output/" + match[1]
        require(re.fullmatch(r"output/[^/]+", name) and
                name.casefold() not in {"output/check.md", "output/.", "output/.."},
                "Use a direct artifact in output/, distinct from check.md")
        outputs.append(name)
    require(inputs, "Declare at least one material input")
    return inputs, outputs, " ".join(fields["check"])


def receipt(verdict, by, stage):
    """Seal the exact human-readable record, including the rule at review time."""
    hashes = stage["hashes"]
    contract_name = next(iter(hashes))
    rows = [verdict, "", f"Checked by: {by}", f"Rule: {stage['rule']}",
            "", "SHA-256 at review:", f"- `{contract_name}` {hashes[contract_name]}"]
    for role in ("inputs", "outputs"):
        rows.extend(["", role.title() + ":"])
        rows.extend(f"- `{name}` {hashes[name] or 'missing'}" for name in stage[role])
    body = "\n".join(rows) + "\n"
    return body + f"<!-- icm-review:{digest(body.encode())} -->\n"


def owned_receipt(text):
    body, _, seal = text.rpartition("<!-- icm-review:")
    return (re.match(r"(pass|fail)\n\nChecked by: .+\nRule: .+\n", body)
            and seal == digest(body.encode()) + " -->\n")


def evaluate(root, folder, seen=(), memo=None):
    """Check only named upstream stages. Unrelated folders are never scanned."""
    require(folder not in seen and len(seen) < 64, "Cyclic or overly deep stage dependencies")
    if memo is None:
        memo = {}
    if folder in memo:
        return memo[folder]
    path = folder / "CONTEXT.md"
    raw = read(local(root, "CONTEXT.md", folder))
    inputs, outputs, rule = contract(raw.decode("utf-8-sig"))
    sources = [local(root, name, folder) for name in inputs]
    products = [local(root, name, folder) for name in outputs]
    check = local(root, "output/check.md", folder)
    previous = document(check)

    def relative(p):
        return p.relative_to(root).as_posix()

    upstream = {}
    for p in sources:
        if p.parent.name.casefold() == "output":
            producer = p.parent.parent
            require(producer != root.parent, "Input has no in-project producer")
            if producer not in upstream:
                upstream[producer] = evaluate(root, producer, (*seen, folder), memo)
            require(relative(p) in upstream[producer]["outputs"], "Undeclared upstream output")
    holds = [relative(stage) for stage, item in upstream.items() if item["status"] != "current"]
    hashes = snapshot(root, [relative(p) for p in [*sources, *products]])
    hashes = {relative(path): digest(raw), **hashes}
    missing = [name for name, value in hashes.items() if value is None]
    empty = [name for name, value in hashes.items() if value == digest(b"")]
    material = {"rule": rule, "inputs": [relative(p) for p in sources],
                "outputs": [relative(p) for p in products], "hashes": hashes}
    state, reviewer = "unverified", None
    if previous:
        m = re.match(r"(pass|fail)\n\nChecked by: (.+)\n", previous)
        if m and previous == receipt(m[1], m[2], material):
            reviewer = m[2]
            state = "current" if m[1] == "pass" else "failed"
        elif "icm-review:" in previous:
            state = "stale"
    if holds:
        state = "blocked"
    elif missing:
        state = "missing"
    elif empty:
        state = "empty"
    memo[folder] = {
        "stage": relative(folder), "status": state, **material, "reviewer": reviewer,
        "drafts": any(check.parent.glob(".icm-draft-*")), "blocked_by": holds,
        "missing": missing, "empty": empty,
        "revision": token(hashes, previous, [item["revision"] for item in upstream.values()])
    }
    return memo[folder]


def review(root, args):
    folder = local(root, args.stage)
    current = evaluate(root, folder)
    if args.record is None:
        require(not args.expect and not args.by, "Recording needs --record pass or fail")
        return current
    require(args.expect == current["revision"], "Material or review changed. Review again.")
    if args.record == "pass":
        require(not (current["blocked_by"] or current["missing"] or current["empty"]),
                "Cannot approve blocked, missing or empty work")
    check = local(root, "output/check.md", folder)
    old = document(check)
    require(old is None or owned_receipt(old),
            "Preserve the legacy or edited check; archive it before recording")
    result = receipt(args.record, plain(args.by), current)
    require(evaluate(root, folder)["revision"] == args.expect, "Changed during review")
    check.parent.mkdir(exist_ok=True)
    replace(check, old, result)
    return evaluate(root, folder)


def pack_files(root, args):
    entry = document(local(root, ENTRY))
    if args.stage and not route(entry):
        info = {"files": [ENTRY] if entry is not None else []}
    else:
        info = checkpoint(root)[-1]
    if args.stage:
        stage = evaluate(root, local(root, args.stage))
        files = info["files"][:2] + [stage["stage"] + "/CONTEXT.md", *stage["inputs"]]
        info.update(files=list(dict.fromkeys(files)), stage_status=stage["status"],
                    blocked_by=stage["blocked_by"], missing=stage["missing"], empty=stage["empty"])
    return info


def main(*, default_home=HOME):
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="verb", required=True)
    init = sub.add_parser("init", help="Set up a new project, or confirm an existing route")
    init.add_argument("--adopt", metavar="FILE", help="Select an existing handoff or confirm the default home")
    init.add_argument("--memory", choices=("automatic", "manual"),
                      help="Memory for new routes (default: automatic). Existing routes stay unchanged.")
    save = sub.add_parser("handoff", help="Read the checkpoint or save against a known revision")
    for field in ("expect", "goal", "progress", "next", "blocker", "resolved", "by"):
        save.add_argument("--" + field)
    save.add_argument("--file", action="append", default=[])
    save.add_argument("--auto", action="store_true",
                      help="Guard an assistant-initiated update against the project's memory setting")
    save.add_argument("--retain", action="append", default=[], metavar="FACT",
                      help="Append a typed line with this checkpoint, e.g. 'Constraint [print]: No printing.'")
    save.add_argument("--focus", metavar="TOPICS",
                      help="Current working topics, comma-separated; omit to reset to broad coverage")
    save.add_argument("--seal", action="store_true",
                      help="Bind reviewed legacy inline facts to an existing checkpoint; requires --expect")
    save.add_argument("--finish", action="store_true")
    inspect = sub.add_parser("audit", help="Check recorded evidence and inline facts without writing")
    inspect.add_argument("--brief", action="store_true", help="Return counts instead of ID and path lists")
    pack = sub.add_parser("pack", help="List the declared files in reading order")
    check = sub.add_parser("check", help="Inspect a stage or record a review against a revision")
    check.add_argument("--record", choices=["pass", "fail"])
    check.add_argument("--expect")
    check.add_argument("--by", help="Actual reviewer or check and outcome details")
    for command in sub.choices.values():
        command.add_argument("root", type=Path, help="Project directory (explicit)")
    pack.add_argument("stage", nargs="?")
    check.add_argument("stage")
    args = parser.parse_args()
    require(not args.root.is_symlink(), "Use the real project root")
    root = args.root.resolve(strict=True)
    require(root.is_dir() and root != root.parent and root != Path.home(), "Choose a project folder")
    writing = args.verb == "init" or (args.verb == "handoff" and args.expect is not None)
    writing = writing or (args.verb == "check" and args.record is not None)
    with locked(root) if writing else nullcontext():
        if args.verb == "init":
            result = initialize(root, args.adopt, default_home=default_home, memory=args.memory)
        elif args.verb == "handoff":
            result = handoff(root, args, retain=args.retain, automatic=args.auto)
        elif args.verb == "audit":
            result = audit(root, brief=args.brief)
        elif args.verb == "check":
            result = review(root, args)
        else:
            result = pack_files(root, args)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return int(result.get("ok") is False or (args.verb == "check" and result["status"] != "current"))


def cli(*, default_home=HOME):
    try:
        return main(default_home=default_home)
    except (OSError, ValueError, RecursionError) as exc:
        print(json.dumps({"error": str(exc)}))
        return 2


if __name__ == "__main__":
    sys.exit(cli())
