"""Run the bundled validator from any project without changing its working directory."""

import sys
from pathlib import Path

# The personal skill can be read-only. Project artifacts belong to the caller's cwd.
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from open_workflow.__main__ import main


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    raise SystemExit(main())
