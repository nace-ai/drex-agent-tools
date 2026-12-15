"""drex-prime-agent install: copies the skill into <agent dir>/skills/drex-decide, safely.

In a checkout the skill sits at prime-agent/drex-decide; the wheel ships it inside the package.
"""

import io
import os
import re
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "src"))

from drex_prime_agent import cli  # noqa: E402

SKILL = HERE.parent / "drex-decide"
cli.SOURCE = SKILL


def install(*argv):
    out, err = io.StringIO(), io.StringIO()
    with redirect_stdout(out), redirect_stderr(err):
        code = cli.main(["install", *argv])
    return code, out.getvalue(), err.getvalue()


def version(pyproject):
    # tomllib is 3.11+ and the package supports 3.10, so read the one line directly.
    return re.search(r'^version = "([^"]+)"$', pyproject.read_text(), re.M).group(1)


class Install(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.agent = Path(self.tmp.name)
        self.dest = self.agent / "skills" / "drex-decide"

    def tearDown(self):
        self.tmp.cleanup()

    def test_copies_the_skill_and_is_idempotent(self):
        code, out, _ = install("--agent-dir", str(self.agent))
        self.assertEqual(code, 0)
        self.assertEqual(
            sorted(p.relative_to(self.dest).as_posix() for p in self.dest.rglob("*") if p.is_file()),
            ["SKILL.md", "pyproject.toml", "src/drex_decide/__init__.py"],
        )
        init = "src/drex_decide/__init__.py"
        self.assertEqual((self.dest / init).read_bytes(), (SKILL / init).read_bytes())
        self.assertIn("export DREX_API_KEY", out)
        # Prime Agent writes bytecode into the skill when it loads it; that is not a difference.
        (self.dest / "src/drex_decide/__pycache__").mkdir()
        (self.dest / "src/drex_decide/__pycache__/__init__.cpython-311.pyc").write_bytes(b"x")
        code, out, _ = install("--agent-dir", str(self.agent))
        self.assertEqual(code, 0)
        self.assertIn("already up to date", out)

    def test_agent_dir_from_prime_agents_variable(self):
        old = os.environ.get("PRIME_AGENT_CODING_AGENT_DIR")
        os.environ["PRIME_AGENT_CODING_AGENT_DIR"] = str(self.agent)
        try:
            self.assertEqual(install()[0], 0)
        finally:
            os.environ.pop("PRIME_AGENT_CODING_AGENT_DIR") if old is None else os.environ.update(
                PRIME_AGENT_CODING_AGENT_DIR=old
            )
        self.assertTrue((self.dest / "SKILL.md").is_file())

    def test_a_different_skill_needs_force(self):
        self.dest.mkdir(parents=True)
        (self.dest / "SKILL.md").write_text("mine")
        code, _, err = install("--agent-dir", str(self.agent))
        self.assertEqual(code, 1)
        self.assertIn("--force", err)
        self.assertEqual((self.dest / "SKILL.md").read_text(), "mine")
        self.assertEqual(install("--agent-dir", str(self.agent), "--force")[0], 0)
        self.assertEqual((self.dest / "SKILL.md").read_bytes(), (SKILL / "SKILL.md").read_bytes())

    def test_refuses_a_symlink(self):
        (self.agent / "skills").mkdir()
        self.dest.symlink_to(self.agent)
        code, _, err = install("--agent-dir", str(self.agent), "--force")
        self.assertEqual(code, 1)
        self.assertIn("not a plain directory", err)


class Versions(unittest.TestCase):
    def test_the_installer_ships_the_skill_version_it_is_named_for(self):
        self.assertEqual(version(HERE.parent / "pyproject.toml"), version(SKILL / "pyproject.toml"))


if __name__ == "__main__":
    unittest.main()
