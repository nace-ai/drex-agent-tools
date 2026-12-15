"""drex-prime-agent: copy the drex-decide skill into Prime Agent's user skills folder. Standard library only.

Usage: drex-prime-agent install [--agent-dir PATH] [--force]
"""

import argparse
import os
import shutil
import sys
from pathlib import Path

SKILL_NAME = "drex-decide"
SOURCE = Path(__file__).resolve().parent / "skill" / SKILL_NAME
SKIP = {"__pycache__", ".DS_Store"}


def _agent_dir(arg):
    # Prime Agent's own lookup: $PRIME_AGENT_CODING_AGENT_DIR, else ~/.prime/agent.
    return Path(arg or os.environ.get("PRIME_AGENT_CODING_AGENT_DIR") or Path.home() / ".prime" / "agent").expanduser()


def _files(root):
    """Every file under root as {relative path: bytes}, without caches."""
    found = {}
    for path in sorted(root.rglob("*")):
        rel = path.relative_to(root)
        if path.is_file() and not SKIP.intersection(rel.parts) and path.suffix != ".pyc":
            found[rel.as_posix()] = path.read_bytes()
    return found


def install(args, out=print, err=lambda m: print(m, file=sys.stderr)):
    source = _files(SOURCE) if SOURCE.is_dir() else {}
    if "SKILL.md" not in source or "pyproject.toml" not in source:
        err(f"The package is incomplete: {SOURCE} has no SKILL.md or pyproject.toml.")
        return 1
    dest = _agent_dir(args.agent_dir) / "skills" / SKILL_NAME
    if dest.is_symlink() or (dest.exists() and not dest.is_dir()):
        err(f"{dest} exists and is not a plain directory; remove it by hand and run again.")
        return 1
    if dest.is_dir() and _files(dest) == source:
        out(f"{dest} is already up to date.")
    else:
        if dest.is_dir():
            if not args.force:
                err(f"{dest} already exists and differs from this version. Run again with --force to replace it.")
                return 1
            shutil.rmtree(dest)
        for rel, data in source.items():
            (dest / rel).parent.mkdir(parents=True, exist_ok=True)
            (dest / rel).write_bytes(data)
        out(f"Installed the {SKILL_NAME} skill to {dest}")
    out("")
    out("Export your Drex key in the shell that starts Prime Agent (create one at https://console.nace.ai/dashboard,")
    out("under API Keys), then start a new session:")
    out("  export DREX_API_KEY=<your key>")
    out("  prime-agent")
    out(f'Check that Prime Agent found it: prime-agent skills | grep -A1 "^{SKILL_NAME}"')
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(prog="drex-prime-agent", description="Install the drex-decide skill into Prime Agent.")
    sub = parser.add_subparsers(dest="command", required=True)
    p = sub.add_parser("install", help=f"copy the skill to <agent dir>/skills/{SKILL_NAME}")
    p.add_argument(
        "--agent-dir", metavar="PATH", help="Prime Agent's directory (default: $PRIME_AGENT_CODING_AGENT_DIR or ~/.prime/agent)"
    )
    p.add_argument("--force", action="store_true", help="replace an existing, different skill directory")
    return install(parser.parse_args(argv))


if __name__ == "__main__":
    sys.exit(main())
