"""Install a self-contained personal skill, without changing existing project files."""

import argparse
import hashlib
import json
import os
from pathlib import Path
import sys

SOURCE = Path(__file__).resolve().parents[1]
FILES = ("SKILL.md", "README.md", "CHANGELOG.md")
DIRECTORIES = ("agents", "docs", "prompts", "templates", "schemas",
               "open_workflow", "scripts", "examples", "tests")
EXTENSIONS = {".md", ".py", ".json", ".svg", ".yaml", ".txt"}
MANIFEST = "installation.json"


def default_destination():
    codex_root = Path(os.environ["CODEX_HOME"]).expanduser() if os.environ.get("CODEX_HOME") else Path.home() / ".codex"
    return codex_root / "skills" / "open-workflow"


def bundle_files(source=SOURCE):
    source = Path(source).resolve()
    paths = [source / name for name in FILES]
    for directory in DIRECTORIES:
        paths.extend(p for p in (source / directory).rglob("*")
                     if p.is_file() and p.suffix in EXTENSIONS and "__pycache__" not in p.parts)
    result = {}
    for path in sorted(paths):
        if path.is_symlink() or not path.resolve().is_relative_to(source):
            raise ValueError(f"bundle contains a linked file outside its source: {path}")
        result[path.relative_to(source).as_posix()] = path.read_bytes()
    for required in ("agents/openai.yaml", "scripts/workflow.py", "open_workflow/__main__.py",
                     "docs/architecture.md", "prompts/master.md", "schemas/run.schema.json"):
        if required not in result:
            raise ValueError(f"incomplete skill bundle: {required}")
    return result


def install(destination, source=SOURCE):
    destination = Path(destination).expanduser().absolute()
    source = Path(source).resolve()
    if destination.is_symlink() or (destination.exists() and not destination.is_dir()):
        raise ValueError(f"destination must be a new skill directory: {destination}")
    if destination.resolve() == source or source.is_relative_to(destination.resolve()):
        raise ValueError("destination must not contain the source repository")
    bundle = bundle_files(source)
    hashes = {name: hashlib.sha256(content).hexdigest() for name, content in bundle.items()}
    manifest = {"format": "open-workflow-skill-v1", "managed_files": hashes}
    if destination.exists():
        # A byte-identical installation is a no-op. Never overwrite local edits or older versions.
        try:
            previous = json.loads((destination / MANIFEST).read_text(encoding="utf-8"))
        except (OSError, ValueError):
            previous = None
        identical = previous == manifest
        for name, digest in hashes.items():
            target = destination / name
            if (target.is_symlink() or not target.resolve().is_relative_to(destination.resolve())
                    or not target.is_file()):
                identical = False
                break
            if hashlib.sha256(target.read_bytes()).hexdigest() != digest:
                identical = False
                break
        if identical:
            return {"ok": True, "status": "already_installed", "destination": str(destination), "files": len(bundle)}
        raise FileExistsError(f"existing installation is preserved: {destination}; use a new --destination or review an update separately")
    # Exclusive creation prevents overwriting an existing destination. No recursive deletion.
    destination.mkdir(parents=True, exist_ok=False)
    for name, content in bundle.items():
        target = destination / name
        target.parent.mkdir(parents=True, exist_ok=True)
        with target.open("xb") as file:
            file.write(content)
    with (destination / MANIFEST).open("x", encoding="utf-8", newline="\n") as file:
        json.dump(manifest, file, ensure_ascii=False, indent=2)
        file.write("\n")
    return {"ok": True, "status": "installed", "destination": str(destination), "files": len(bundle)}


def main(argv=None):
    parser = argparse.ArgumentParser(description="Install open-workflow as a personal Codex skill")
    parser.add_argument("--destination", type=Path, default=default_destination(),
                        help="Full skill directory; default: $CODEX_HOME/skills/open-workflow or ~/.codex/skills/open-workflow")
    args = parser.parse_args(argv)
    try:
        print(json.dumps(install(args.destination), ensure_ascii=False, indent=2))
        return 0
    except (OSError, ValueError) as exc:
        print(json.dumps({"ok": False, "errors": [str(exc)]}, ensure_ascii=False))
        return 1


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    raise SystemExit(main())
