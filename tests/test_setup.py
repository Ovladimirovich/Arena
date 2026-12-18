"""Offline smoke tests for the installer, using a disposable home directory."""

import json
import os
from pathlib import Path
import stat
import subprocess
import tempfile
import unittest


ROOT = Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "setup.sh"
MODEL_RESPONSE = json.dumps({
    "gatewayUrl": "https://api.arena.ai",
    "data": [{"id": "coding-router-preview"}],
})


class InstallerTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="arena-setup-test-")
        self.addCleanup(self.temp.cleanup)
        self.home = Path(self.temp.name)
        fake_bin = self.home / "bin"
        fake_bin.mkdir()
        # The test hook supplies the response; fail closed if curl is ever called.
        curl = fake_bin / "curl"
        curl.write_text("#!/bin/sh\necho 'Unexpected network request' >&2\nexit 99\n")
        curl.chmod(0o755)
        self.env = {
            "HOME": str(self.home),
            "XDG_CONFIG_HOME": str(self.home / ".config"),
            "CLAUDE_CONFIG_DIR": str(self.home / ".claude"),
            "OPENCODE_CONFIG_DIR": str(self.home / ".config" / "opencode"),
            "CODEX_HOME": str(self.home / ".codex"),
            "TMPDIR": str(self.home),
            "PATH": str(fake_bin) + os.pathsep + os.environ.get("PATH", os.defpath),
            "ARENA_SETUP_NONINTERACTIVE": "1",
            "ARENA_SETUP_HARNESSES": "claude,opencode,codex",
            "ARENA_SETUP_AUTH": "key",
            "ARENA_SETUP_TEST_TOKEN_STATUS": "200",
            "ARENA_SETUP_TEST_MODELS": MODEL_RESPONSE,
            "ARENA_SETUP_TEST_RUNNING_SESSIONS": "0",
            "ARENA_SETUP_TEST_RUNNING_OPENCODE_SESSIONS": "0",
            "ARENA_SETUP_TEST_RUNNING_CODEX_SESSIONS": "0",
        }

    def run_setup(self, answers, *, success=True, **env):
        result = subprocess.run(
            ["bash", str(SCRIPT)], input=answers, text=True,
            stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
            env={**self.env, **env}, timeout=45,
        )
        if success:
            self.assertEqual(result.returncode, 0, result.stdout)
        else:
            self.assertNotEqual(result.returncode, 0, result.stdout)
        self.assertNotIn("Unexpected network request", result.stdout)
        return result

    def write(self, relative, contents):
        path = self.home / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(contents, encoding="utf-8")
        return path

    def test_install_repeat_and_uninstall_restore_existing_settings(self):
        claude = self.write(".claude/settings.json", '{"customSetting": true}\n')
        opencode = self.write(".config/opencode/opencode.json", '{"theme": "dark"}\n')
        codex = self.write(".codex/config.toml", 'approval_policy = "never"\n')
        self.run_setup("\nfake-test-key\n")
        token = self.home / ".arena/token"
        self.assertEqual(token.read_text(), "fake-test-key")
        self.assertEqual(stat.S_IMODE(token.stat().st_mode), 0o600)
        self.assertIn("apiKeyHelper", json.loads(claude.read_text()))
        self.assertIn("arena", json.loads(opencode.read_text())["provider"])
        self.assertIn('model_provider = "arena"', codex.read_text())
        # Reinstalling must not replace the original baseline used for undo.
        self.run_setup("\n\n")
        self.run_setup("uninstall\n\n")
        self.assertEqual(json.loads(claude.read_text()), {"customSetting": True})
        self.assertEqual(json.loads(opencode.read_text()), {"theme": "dark"})
        self.assertEqual(codex.read_text(), 'approval_policy = "never"\n')
        self.assertFalse(token.exists())
        self.assertFalse((self.home / ".arena/install-state.json").exists())

    def test_uninstall_preserves_user_changes_after_install(self):
        self.run_setup("\nfake-test-key\n", ARENA_SETUP_HARNESSES="claude")
        path = self.home / ".claude/settings.json"
        config = json.loads(path.read_text())
        config["env"]["ANTHROPIC_MODEL"] = "my-own-model"
        config["customSetting"] = "keep me"
        path.write_text(json.dumps(config), encoding="utf-8")
        self.run_setup("uninstall\n\n", ARENA_SETUP_HARNESSES="claude")
        config = json.loads(path.read_text())
        self.assertEqual(config["env"]["ANTHROPIC_MODEL"], "my-own-model")
        self.assertEqual(config["customSetting"], "keep me")

    def test_invalid_model_response_does_not_change_configuration(self):
        path = self.write(".claude/settings.json", '{"customSetting": true}\n')
        original = path.read_bytes()
        self.run_setup("\nfake-test-key\n", success=False,
                       ARENA_SETUP_HARNESSES="claude", ARENA_SETUP_TEST_MODELS="{}")
        self.assertEqual(path.read_bytes(), original)
        self.assertFalse((self.home / ".arena/token").exists())
        self.assertFalse((self.home / ".arena/install-state.json").exists())

    def test_failed_install_rolls_back_changes(self):
        path = self.write(".claude/settings.json", '{"customSetting": true}\n')
        original = path.read_bytes()
        self.run_setup("\nfake-test-key\n", success=False,
                       ARENA_SETUP_HARNESSES="claude", ARENA_SETUP_TEST_FAIL_AT="after-settings")
        self.assertEqual(path.read_bytes(), original)
        self.assertFalse((self.home / ".arena/token").exists())
        self.assertFalse((self.home / ".arena/install-state.json").exists())
        self.assertFalse((self.home / ".arena/install-transaction.json").exists())

    def test_rejected_key_is_not_saved(self):
        self.run_setup("\nfake-test-key\nn\n", success=False,
                       ARENA_SETUP_HARNESSES="claude", ARENA_SETUP_TEST_TOKEN_STATUS="401")
        self.assertFalse((self.home / ".arena/token").exists())
        self.assertFalse((self.home / ".claude/settings.json").exists())

    def test_sync_without_installation_is_safe(self):
        result = self.run_setup("", ARENA_SETUP_ACTION="sync")
        self.assertIn("No Arena tools installed", result.stdout)
        self.assertFalse((self.home / ".arena/token").exists())


if __name__ == "__main__":
    unittest.main()
