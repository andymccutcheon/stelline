#!/usr/bin/env python3
"""List, install or verify Stelline skills. Run from a trusted copy of the kit."""
import argparse
from pathlib import Path
import stat
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import stelline
from companion import main
from stelline import require

KIT = Path(__file__).resolve().parents[1]
SPECIALISTS = tuple("stelline-" + verb for verb in
                    "init start memory pause compact bridge audit wrap architect".split())
NAMES = ("stelline", *SPECIALISTS)

# Only ship named resources. Never walk the checkout, a working project or Git history.
RESOURCES = {
    "": "SKILL.md LICENSE README.md USER-GUIDE.md CONTRIBUTING.md SECURITY.md stelline",
    "scripts": ("stelline.py skills.py bridge.py bridge_files.py companion.py compact.py "
                "icm.py index.py links.py quotes.py viz.py"),
    "references": ("architecture.md bridge.md bundle-from-sources.md compaction.md "
                   "continuity.md core.md forms.md protocol.md system-map.md"),
    "assets": "stelline-header.jpg",
    "skills": "README.md",
    "assets/templates": ("CONTEXT.md bundle-schema.md claim.md concept.md context-map-node.md "
                         "context-map-schema.md continuity-entry.md continuity-handoff.md entry.md "
                         "keep-out.txt object.md plan.md process.md questionnaire.md source.md "
                         "stage-CONTEXT.md"),
    "evals": ("README.md companions.md companions.py pilot.md reader-log.md skills.py "
               "transfer.md verify.py working.py"),
    "evals/fixtures/museum": ("01_label/CONTEXT.md 01_label/output/label.md 02_print/CONTEXT.md "
                              "02_print/output/sheet.md audio/CONTEXT.md audio/output/intro.md "
                              "claims/count.md sources/interview.txt"),
}


def package():
    files = {}
    for folder, items in RESOURCES.items():
        for item in items.split():
            key = Path(folder) / item
            files[Path("stelline") / key] = stelline.read(stelline.local(KIT, key.as_posix()))
    for name in SPECIALISTS:
        key = f"skills/{name}.md"
        card = stelline.read(stelline.local(KIT, key))
        files[Path("stelline") / key] = card
        # Exactly one SKILL.md per folder, with one shared copy of the protocol.
        files[Path(name) / "SKILL.md"] = card.replace(b"../references/", b"../stelline/references/")
        files[Path(name) / "LICENSE"] = files[Path("stelline/LICENSE")]
    for name in NAMES:
        entry = files[Path(name) / "SKILL.md"].decode("utf-8")
        require(entry.startswith(f"---\nname: {name}\ndescription: ") and
                "references/protocol.md" in entry, f"Check the {name} instructions")
    return files


def destination(raw):
    require(".." not in raw.parts, "Choose a direct skills directory")
    path = raw.absolute()
    require(not any(p.is_symlink() for p in (path, *path.parents)), "Use the real directory")
    path = path.resolve(strict=False)
    require(path != path.parent and path != Path.home().resolve() and
            path != KIT and KIT not in path.parents and path not in KIT.parents and
            not any(p.casefold() in (".git", ".ssh") for p in path.parts),
            "Use a dedicated skills directory and a separate trusted source kit")
    require(path.parent.is_dir() and (not path.exists() or path.is_dir()),
            "Choose a skills directory with an existing parent")
    stelline.no_collision(path)
    return path


def directories(files):
    return {p for key in files for p in key.parents if p != Path(".")}


def present(dest, files):
    """Allow a fresh install or a complete byte-identical suite. Never merge folders."""
    if not dest.exists():
        return False
    found = []
    for name in NAMES:
        folder = dest / name
        stelline.no_collision(folder)
        require(not folder.is_symlink(), f"Refusing linked {name}")
        if folder.exists():
            found.append(folder)
    if not found:
        return False
    require(len(found) == len(NAMES), "Partial or conflicting installation; use a clean destination")
    expected = set(files) | directories(files)
    seen = set()
    while found:
        path = found.pop()
        key = path.relative_to(dest)
        require(key in expected and not path.is_symlink(), "Unexpected file or link in installed suite")
        seen.add(key)
        if key in files:
            require(stelline.read(path) == files[key], f"Preserve changed file: {key}")
            if key == Path("stelline/stelline"):
                require(path.stat().st_mode & stat.S_IXUSR, "Launcher is not executable")
        else:
            require(path.is_dir(), f"Expected skill directory: {key}")
            found.extend(path.iterdir())
    require(seen == expected, "Missing installed files; use a clean destination")
    return True


def install(dest, files):
    # Exclusive creation plus a directory lock protects cooperating local writers.
    # On failure remove only our unchanged files and now-empty directories.
    made, written = [], []
    try:
        if not dest.exists():
            dest.mkdir(mode=0o700)
            made.append(dest)
        for key in sorted(directories(files)):
            folder = dest / key
            folder.mkdir(mode=0o700)
            made.append(folder)
        for key, data in files.items():
            path = dest / key
            with path.open("xb") as stream:
                written.append((path, data))
                stream.write(data)
            if key == Path("stelline/stelline"):
                path.chmod(0o700)
        require(present(dest, files), "Could not verify installation")
    except BaseException:
        for path, data in reversed(written):
            try:
                if stelline.read(path) == data:
                    path.unlink()
            except (ValueError, OSError):
                pass
        for folder in reversed(made):
            try:
                folder.rmdir()
            except OSError:
                pass
        raise


def cli():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="action", required=True)
    sub.add_parser("list", help="List available skill names")
    for action in ("install", "verify"):
        command = sub.add_parser(action, allow_abbrev=False)
        command.add_argument("directory", type=Path, help="Client skills directory, outside the kit")
        if action == "install":
            command.add_argument("--dry-run", action="store_true", help="Check without writing")
    args = parser.parse_args()
    files = package()
    report = {"skills": NAMES, "files": len(files)}
    if args.action == "list":
        return report
    dest = destination(args.directory)
    if args.action == "verify":
        require(present(dest, files), "Suite is not installed here")
        return dict(report, status="verified")
    if args.dry_run:
        return dict(report, status="unchanged" if present(dest, files) else "would install")
    with stelline.locked(dest if dest.exists() else dest.parent):
        if present(dest, files):
            return dict(report, status="unchanged")
        install(dest, files)
    return dict(report, status="installed")


if __name__ == "__main__":
    sys.exit(main(cli))
