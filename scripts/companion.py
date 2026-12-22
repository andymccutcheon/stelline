"""Small shared boundaries for the two optional companions. Core remains standalone."""
import json
from pathlib import Path
import re
import sys

import stelline
from stelline import require


# Best-effort tripwires. Only use material deliberately cleared for a handoff.
SECRET = re.compile(
    r"(?i)-----BEGIN [^-]*PRIVATE KEY|(?:bearer|basic)\s+[a-z0-9/+_.=-]{8,}|"
    r"\b(?:api[-_ ]?key|access[-_ ]?token|auth[-_ ]?token|token|password|secret)"
    r"[\s\"']*[:=]\s*\S|(?:sk-|gh[pousr]_|github_pat_|AKIA)[a-zA-Z0-9_-]{12,}|"
    r"://[^\s/]+:[^\s/]+@"
)
PRIVATE = re.compile(
    r"(?i)^(?:\.git|\.ssh|\.aws|\.gnupg|\.config|\.netrc|\.npmrc|\.pypirc|\.docker|"
    r"\.kube|\.env.*|\.venv|id_(?:rsa|ed25519).*|.*(?:credential|secret|passwd|"
    r"password|auth\.json|token\.json).*|.*\.(?:pem|key|p12|pfx|kdbx))$"
)


def safe_text(value):
    require(not SECRET.search(value), "Potential credential; remove it before proceeding")
    require(not re.search(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f\u202a-\u202e\u2066-\u2069]", value),
            "Unsupported control characters")
    return value


def direct(raw):
    p = Path(raw)
    require(".." not in p.parts, "Use a direct path without parent traversal")
    p = p.absolute()
    for item in (*reversed(p.parents), p):
        require(not item.is_symlink(), "Use a direct path without symlinks")
    require(not any(PRIVATE.fullmatch(part) for part in p.parts), "Restricted path")
    return p.resolve(strict=False)


def project(raw):
    p = direct(raw)
    require(p.is_dir() and p != p.parent and p != Path.home().resolve(),
            "Choose a specific existing project directory")
    return p


def outside(root, raw):
    p = direct(raw)
    require(p != root and root not in p.parents and p not in root.parents
            and p.parent.is_dir() and not PRIVATE.fullmatch(p.name)
            and ".git" not in p.parts, "Use an external path with an existing parent")
    stelline.no_collision(p)
    return p


def relative(root, name):
    require(isinstance(name, str) and name and Path(name).as_posix() == name and
            ".." not in Path(name).parts and name != "." and
            all(not PRIVATE.fullmatch(part) for part in Path(name).parts),
            "Expected a direct, non-sensitive relative file path")
    safe_text(name)
    return stelline.local(root, name)


def main(fn):
    try:
        result = fn()
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return int(result.get("ok") is False)
    except (ValueError, OSError, RecursionError) as exc:
        # Avoid echoing rejected input, system paths or secret material.
        reason = "Inaccessible file, path conflict or busy writer" if isinstance(exc, OSError) else str(exc)
        if isinstance(exc, UnicodeError) or SECRET.search(reason):
            reason = "Unsupported or sensitive content"
        print(json.dumps({"ok": False, "error": reason}))
        return 2
