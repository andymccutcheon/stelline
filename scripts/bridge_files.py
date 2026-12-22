"""Bounded inspection and reversible Markdown moves for Stelline Bridge. No project code runs."""
from pathlib import Path
import posixpath
import re
import stat
import unicodedata
from urllib.parse import quote, unquote

import stelline
from companion import PRIVATE, SECRET, relative, require, safe_text

IGNORE = {".git", ".hg", ".svn", ".triad", "node_modules", "__pycache__", ".venv",
          ".cache", ".tox", ".mypy_cache", ".pytest_cache"}
INSTRUCTIONS = {"agents.md", "claude.md", "gemini.md", "context.md", "skill.md"}
OWNER = re.compile(r"(?i)^(?:.*handoff.*|resume|session[-_]state|orientation)\.md$")
AUTOMATION = {"makefile", "package.json", "pyproject.toml", "cargo.toml", "justfile",
              "dockerfile", "go.mod", "taskfile.yml"}
LINK = re.compile(r"(!?\[[^\]\n]*\]\()(<[^>\n]+>|[^\s()<>]+)(\))")


def fold(name):
    return unicodedata.normalize("NFC", name).casefold()


def reported_status(root, data):
    """Optional caller-supplied porcelain v1 -z; no Git hooks or filters run here."""
    require(len(data) <= stelline.LIMIT and (not data or data.endswith(b"\0")),
            "Expected a bounded NUL-terminated Git status")
    result = {"working": [], "staged": [], "untracked": [], "renamed_from": [], "restricted": 0}
    rows = iter(data.decode("utf-8").split("\0")[:-1])

    def add(kind, name):
        if any(PRIVATE.fullmatch(s) for s in Path(name).parts) or SECRET.search(name):
            result["restricted"] += 1
            return
        relative(root, name)
        result[kind].append(name)

    for line in rows:
        require(re.fullmatch(r"(?:[ MADRCUT]{2}|\?\?) .+", line), "Invalid Git status record")
        xy, name = line[:2], line[3:]
        if xy == "??":
            add("untracked", name)
        else:
            if xy[0] != " ":
                add("staged", name)
            if xy[1] != " ":
                add("working", name)
            if "R" in xy or "C" in xy:
                add("renamed_from", next(rows, ""))
    return result


def movable(name):
    p = Path(name)
    return (p.suffix.lower() == ".md" and not any(s.startswith(".") for s in p.parts)
            and p.name.lower() not in INSTRUCTIONS | {"readme.md", "check.md", "license.md"}
            and not OWNER.match(p.name) and "output" not in map(str.lower, p.parts))


def inspect(root):
    """Bind plans to actual working bytes, including files absent from Git."""
    files, listing, dirs, owners, rules, automation = {}, {}, [], [], [], []
    issues, exclusions, spellings, sensitive = [], [], {}, 0
    candidates = []
    budget = 128 * 1024 * 1024

    def scan(folder):
        nonlocal budget, sensitive
        for p in sorted(folder.iterdir()):
            name = p.relative_to(root).as_posix()
            require(len(listing) < 20000, "Inventory limit reached; select a smaller project")
            key, leaf = fold(name), fold(p.name)
            if key in spellings:
                issues.append("Case or normalization collision")
            spellings[key] = name
            st = p.lstat()
            mode = stat.S_IMODE(st.st_mode)
            listing[name] = (st.st_mode, st.st_size, st.st_mtime_ns)
            if p.is_symlink():
                issues.append("Symbolic link present; no in-place writes")
                continue
            if (PRIVATE.fullmatch(p.name) and leaf != ".git") or SECRET.search(name):
                sensitive += 1
                continue
            if leaf in IGNORE:
                if leaf == ".git" and folder != root:
                    issues.append("Nested Git worktree")
                listing[name] = ("excluded", st.st_mode)
                exclusions.append(name if not SECRET.search(name) else "<restricted>")
                continue
            try:
                relative(root, name)
            except ValueError:
                issues.append("Unsupported filename")
                continue
            if leaf.startswith(".icm-draft-"):
                issues.append("Resolve interrupted saves first")
                continue
            if stat.S_ISDIR(st.st_mode):
                dirs.append(name)
                scan(p)
                listing[name] = ("dir", mode)
                continue
            if not stat.S_ISREG(st.st_mode) or st.st_nlink != 1:
                issues.append("Special file or hardlink present")
                continue
            if st.st_size > stelline.LIMIT or st.st_size > budget:
                issues.append("File or inventory exceeds inspection budget: " + name)
                continue
            data = stelline.read(p)
            budget -= len(data)
            listing[name] = ("file", mode, stelline.digest(data))
            if OWNER.match(leaf) or key in {".agent/state.md", ".claude/handoff.md",
                                             "session.md", "state.md", "handover.md"}:
                owners.append(name)
            elif leaf in {"todo.md", "tasks.md", "work-queue.md", "progress.md", "decisions.md",
                          "plan.md", "status.md", "roadmap.md", "check.md"}:
                candidates.append(name)
            if leaf in INSTRUCTIONS:
                rules.append(name)
            if leaf in AUTOMATION or key.startswith(".github/workflows/") or leaf.endswith(".sh"):
                automation.append(name)
            files[name] = listing[name][1:]
    scan(root)
    for name in rules:
        if "/" in name:
            continue
        content = stelline.document(root / name)
        if "icm-route:" in content:
            issues.append("Existing managed route; use its owner" if name == stelline.ENTRY
                          else "Additional managed route in " + name)
        for line in content.splitlines():
            if "icm-route:v2 " in content and line.startswith("At pause or finish, update only the current checkpoint."):
                continue
            if re.search(r"(?i)handoff|session[-_ ]state|at pause|resume from", line):
                if not any(o in line for o in owners) and "icm-route:v2 " not in content:
                    issues.append("Unresolved continuity instructions in " + name)
                elif any(o in line for o in owners):
                    # Keep a generated route or a backticked filename intact,
                    # including spaces. A suffix of a longer path is ambiguous.
                    marker = re.fullmatch(r"<!-- icm-route:v2 (.+) -->", line)
                    paths = [marker[1]] if marker else re.findall(r"`([^`]+)`", line)
                    if not marker:
                        # Older routes can be fragments or command examples.
                        # A literal inventoried filename takes precedence.
                        plain = re.sub(r"`([^`]+)`", lambda m: "" if m[1] in files else m[1], line)
                        paths.extend(re.findall(r"[\w./-]+\.md", plain))
                    if not any(o in paths for o in owners):
                        issues.append("Ambiguous handoff path in " + name)
    if len(owners) > 1:
        issues.append("Multiple possible checkpoint owners; reconcile before integration")
    return {
        "revision": stelline.token(listing), "files": files, "directories": dirs, "owners": owners,
        "instructions": rules, "automation": automation, "work_records": candidates,
        "issues": sorted(set(issues)),
        "excluded": exclusions, "private_paths_skipped": sensitive,
        "git": "Working bytes include local edits and untracked files. Index and refs not read."
               if ".git" in listing else "No local Git directory observed.",
        "unknown": ["Running writers, external consumers, ownership intent, and unsaved buffers",
                    "Test results and paths inside excluded or restricted areas"],
        "recommendation": ("Stay external; resolve reported risks first." if issues else
                           "Keep the existing layout. Rehearse only the continuity changes you need.")
    }


def payload(root, name):
    path = relative(root, name)
    if not path.exists():
        return None
    data = stelline.read(path)
    mode = stat.S_IMODE(path.stat().st_mode)
    require(mode <= 0o777, "Unsupported permission bits")
    text = safe_text(data.decode("utf-8"))
    return [mode, text]


def verify_names(root, names):
    """Check existing and proposed ancestors, including insensitive filesystems."""
    seen = {}
    for name in names:
        p = relative(root, name)
        for entry in (p, *p.parents):
            if entry == root:
                break
            key = fold(str(entry))
            require(seen.setdefault(key, entry) == entry, "Proposed names collide")
            if entry.parent.is_dir():
                stelline.no_collision(entry)
            if entry != p:
                require(not entry.exists() or entry.is_dir(), "Parent is not a directory")
                require(entry.relative_to(root).as_posix() not in names, "Conflicting parent and file")


def check_removed_handoff(root, files, unchanged, undo, home):
    """Check the final layout, including Markdown outside the selected files."""
    target = fold(home)
    for name in sorted(set(files) | set(unchanged) | set(undo)):
        if not name.lower().endswith(".md"):
            continue
        if name in undo:
            if undo[name] is None:
                continue
            text = undo[name][1]
        else:
            text = stelline.document(unchanged.get(name, root / name))
            require(text is not None, "Project changed; inspect again")
        for match in LINK.finditer(text):
            raw = match[2].strip("<>")
            if raw.startswith(("#", "/")) or re.match(r"^[a-zA-Z][\w+.-]*:", raw):
                continue
            path = unquote(raw.partition("#")[0].partition("?")[0])
            key = posixpath.normpath(posixpath.join(posixpath.dirname(name), path))
            require(fold(key) != target,
                    f"Rollback would break a link in {name}; update the reference to {home} first")


def rewrite(text, old, new, moves, paths):
    def change(match):
        raw = match[2].strip("<>")
        if raw.startswith("#") or re.match(r"^[a-zA-Z][\w+.-]*:", raw):
            return match[0]
        path, anchor, fragment = raw.partition("#")
        path = unquote(path)
        require(not path.startswith("/") and "?" not in path and "\\" not in path,
                "Unsupported Markdown path in " + old)
        key = posixpath.normpath(posixpath.join(posixpath.dirname(old), path))
        if old == new and key not in moves:
            require(fold(key) not in {fold(s) for s in moves}, "Ambiguous path spelling")
            return match[0]
        require(key in paths, "Missing or external Markdown target in " + old)
        rel = posixpath.relpath(moves.get(key, key), posixpath.dirname(new) or ".")
        if path.startswith("./") and not rel.startswith("."):
            rel = "./" + rel
        link = (f"<{rel}>" if match[2].startswith("<") else quote(rel, safe="/-_.~"))
        return match[1] + link + anchor + fragment + match[3]

    if old != new:
        require(not re.search(r"(?m)^(?:---|\s*\[.+\]:)|\[\[|`[^`\n]*[/\.][^`\n]*`|"
                              r"\b(?:src|href)=|\]\(", LINK.sub("", text)),
                "Unsupported outbound reference in " + old)
    return LINK.sub(change, text)


def reorganize(root, inv, moves, *, unchanged=None, handoff=None):
    """Return only changed paths. Unknown path consumers stop a move."""
    if not moves:
        return {}
    require(len(moves) <= 50 and len(set(moves.values())) == len(moves),
            "Expected distinct document destinations, at most 50")
    verify_names(root, set(moves) | set(moves.values()))
    files = {name: root / name for name in inv["files"]}
    files.update(unchanged or {})
    for old, new in moves.items():
        require(movable(old) and movable(new) and old in files and
                not relative(root, new).exists() and fold(new) != fold(old),
                "Move only ordinary Markdown documents to vacant paths")
        require(all(not set(map(fold, Path(n).parts)) & IGNORE for n in (old, new)),
                "Excluded destinations are unsupported")
    targets = {fold(Path(key).name) for key in moves}
    home = None
    if handoff:
        home, prose = handoff
        if prose is None:
            files.pop(home, None)
        else:
            remaining = fold(unquote(LINK.sub("", prose)))
            require(not any(t in remaining for t in targets)
                    and not any(key.casefold() in prose.casefold() for key in moves)
                    and rewrite(prose, home, home, moves, files) == prose,
                    "Checkpoint prose refers to a moved file; reconcile manually")
    changed = {}
    for name, path in files.items():
        if name == home:
            continue
        data = stelline.read(path)
        # A binary consumer cannot be ruled out. Do not guess how to rewrite it.
        try:
            body = data.decode("utf-8")
        except UnicodeDecodeError:
            body = None
        require(body is not None and "\0" not in body,
                f"Cannot check references in binary or non-UTF-8 file: {name}. "
                "Preserve the file and any recovery copies. Review its dependencies manually "
                "before moving documents or retrying rollback.")
        is_md = name.lower().endswith(".md")
        remaining = LINK.sub("", body) if is_md else body
        normalized = fold(unquote(remaining))
        if any(t in normalized for t in targets):
            raise ValueError("Possible unhandled reference in " + name)
        if not is_md:
            continue
        dest = moves.get(name, name)
        edited = rewrite(body, name, dest, moves, files)
        if dest != name or edited != body:
            require(movable(name) or fold(Path(name).name) == "readme.md",
                    "Protected path consumer in " + name)
            safe_text(edited)
            require(name in inv["files"], "Unreviewed path consumer in " + name)
            changed[dest] = [inv["files"][name][0], edited]
            if dest != name:
                changed[name] = None
    return changed
