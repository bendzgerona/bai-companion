"""Zero-dependency stdlib unittest suite for bai-companion pre-release checks."""

from __future__ import annotations

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))

from bai_companion.builder import build_companion
from bai_companion.config import load_config


class TestBaiCompanion(unittest.TestCase):
    def test_posix_sh_syntax(self) -> None:
        for script in ("bin/bai-companion", "bin/lightflow"):
            res = subprocess.run(["/bin/sh", "-n", str(REPO_ROOT / script)], capture_output=True, text=True)
            self.assertEqual(res.returncode, 0, f"{script} failed /bin/sh -n: {res.stderr}")

    def test_no_hardcoded_termux_paths_in_core(self) -> None:
        core_files = [
            *REPO_ROOT.glob("bai_companion/*.py"),
            *REPO_ROOT.glob("templates/*.tmpl"),
            REPO_ROOT / "bin" / "bai-companion",
            REPO_ROOT / "bin" / "lightflow",
            REPO_ROOT / "pyproject.toml",
        ]
        for f in core_files:
            text = f.read_text(encoding="utf-8")
            self.assertNotIn("com.termux", text, f"Hardcoded Termux path found in {f.relative_to(REPO_ROOT)}")

    def test_config_and_build_offline_with_hooks(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            marker = tmp_path / "hook_ran.txt"
            cfg_file = tmp_path / "companion.toml"
            cfg_file.write_text(
                f"""
[agent]
name = "test-agent"
purpose = "Offline unit test companion"

[sources]
git_repos = []
man_pages = []
ctx7 = []

[hooks]
post_build = "echo ok > '{marker}'"
pre_gate = "echo pre"
post_gate = "echo post"
""",
                encoding="utf-8",
            )
            cfg = load_config(cfg_file)
            res = build_companion(cfg)
            self.assertTrue(marker.exists(), "post_build hook did not execute")
            self.assertTrue(Path(res["agents_md"]).exists())
            self.assertTrue(Path(res["lightflow_yaml"]).exists())
            self.assertTrue(Path(res["bundle"]).exists())

            lf_yaml = Path(res["lightflow_yaml"]).read_text(encoding="utf-8")
            self.assertIn("strict_expressions: true", lf_yaml)
            self.assertIn("name: test-agent", lf_yaml)
            self.assertIn("name: build", lf_yaml)

    def test_lightflow_cli_suspends_at_intent_gate(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            cfg_file = tmp_path / "companion.toml"
            cfg_file.write_text('[agent]\nname = "gate-test"\npurpose = "Gate test"\n', encoding="utf-8")
            cfg = load_config(cfg_file)
            res = build_companion(cfg)

            env = dict(subprocess.os.environ)
            env["LIGHTFLOW_STATE_DIR"] = str(tmp_path / "lf-state")
            proc = subprocess.run(
                [
                    str(REPO_ROOT / "bin" / "lightflow"),
                    "start",
                    f"--lightflow={res['lightflow_yaml']}",
                    "--log_id=unit-gate",
                    "--force",
                ],
                env=env,
                capture_output=True,
                text=True,
            )
            self.assertEqual(proc.returncode, 2, f"Expected exit 2 (SUSPENDED), got {proc.returncode}: {proc.stdout}\n{proc.stderr}")
            self.assertIn("operator action 'intent'", proc.stdout)


if __name__ == "__main__":
    unittest.main()
