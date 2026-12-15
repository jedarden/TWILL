"""`make install` entry point (plan §13.1).

Covers the two things install lays down — the ``~/.local/bin`` symlink and the
config skeleton — plus the refusals that keep it from ever clobbering operator
state.  Every test redirects ``HOME`` at a throwaway directory, so the target
must resolve its paths from ``$(HOME)`` and never from anything global.
"""

import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKELETON = ROOT / "config.toml.skeleton"
SYSTEMD_SOURCE = ROOT / "systemd"
sys.path.insert(0, str(ROOT))

from twill_config import ConfigError, load_config  # noqa: E402
from twill_lock import StateLock  # noqa: E402


def run_install(home: Path) -> subprocess.CompletedProcess:
    return subprocess.run(
        ["make", "-C", str(ROOT), "install"],
        env={**os.environ, "HOME": str(home)},
        text=True,
        capture_output=True,
        check=False,
    )


def run_installed(home: Path, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        [str(home / ".local" / "bin" / "twill"), *args],
        cwd=home,
        env={**os.environ, "HOME": str(home)},
        text=True,
        capture_output=True,
        check=False,
    )


@unittest.skipUnless(shutil.which("make"), "make is not installed")
class InstallTests(unittest.TestCase):
    def setUp(self):
        self._home_dir = tempfile.TemporaryDirectory()
        self.home = Path(self._home_dir.name)

    def tearDown(self):
        self._home_dir.cleanup()

    def link(self) -> Path:
        return self.home / ".local" / "bin" / "twill"

    def config(self) -> Path:
        return self.home / ".config" / "twill" / "config.toml"

    def user_units(self) -> Path:
        return self.home / ".config" / "systemd" / "user"

    def test_install_symlinks_twill_and_lays_down_the_skeleton(self):
        result = run_install(self.home)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertTrue(self.link().is_symlink())
        self.assertEqual(os.path.realpath(self.link()), str(ROOT / "twill"))
        self.assertEqual(self.config().read_text(), SKELETON.read_text())
        self.assertEqual(
            self.config().stat().st_mode & 0o777, 0o600, "config holds operator paths"
        )
        for unit_name in (
            "twill-ingest.service",
            "twill-ingest.timer",
            "twill-measure.service",
            "twill-measure.timer",
            "twill-digest.service",
            "twill-digest.timer",
        ):
            installed = self.user_units() / unit_name
            self.assertEqual(installed.read_text(), (SYSTEMD_SOURCE / unit_name).read_text())
            self.assertEqual(installed.stat().st_mode & 0o777, 0o644)

    def test_optional_feed_install_is_disabled_and_preserves_operator_policy(self):
        self.assertEqual(run_install(self.home).returncode, 0)
        link = self.home / '.local/bin/twill-archive-feed'
        self.assertTrue(link.is_symlink())
        self.assertEqual(link.resolve(), ROOT / 'scripts/export-archive-transcripts.py')
        self.assertTrue(os.access(link, os.X_OK))
        policy = self.home / '.config/twill/archive-feed.json'
        installed = json.loads(policy.read_text())
        self.assertFalse(installed['enabled'])
        self.assertEqual(installed['endpoint_url'], 'https://armor-ardenone-cluster-ts.ardenone.com:8444')
        self.assertEqual(installed['bucket'], 'armor-v2')
        self.assertEqual(policy.stat().st_mode & 0o777, 0o600)
        for unit_name in ('twill-discover.service', 'twill-discover.timer',
                          'twill-archive-feed.service', 'twill-archive-feed.timer'):
            self.assertEqual((self.user_units() / unit_name).read_bytes(), (SYSTEMD_SOURCE / unit_name).read_bytes())
        policy.write_text('{"enabled": true, "operator": "preserve"}\n')
        self.assertEqual(run_install(self.home).returncode, 0)
        self.assertEqual(json.loads(policy.read_text())['operator'], 'preserve')
        policy.write_text('{"schema_version": "twill-archive-feed/v1", "enabled": false}\n')
        result = subprocess.run([str(link), '--policy', str(policy)], cwd=self.home,
                                env=dict(os.environ, HOME=str(self.home)), capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertFalse(json.loads(result.stdout)['enabled'])

    def test_hourly_timer_is_persistent_and_serializes_ingest_before_detect(self):
        self.assertEqual(run_install(self.home).returncode, 0)
        timer = (self.user_units() / "twill-ingest.timer").read_text()
        service = (self.user_units() / "twill-ingest.service").read_text()

        self.assertIn("OnCalendar=hourly", timer)
        self.assertIn("Persistent=true", timer)
        self.assertIn("Unit=twill-ingest.service", timer)
        self.assertIn("Type=oneshot", service)
        self.assertIn("MemoryMax=2G", service)
        self.assertIn("CPUQuota=100%", service)
        self.assertIn("ExecStart=/usr/bin/env %h/.local/bin/twill ingest --limit 120", service)
        self.assertLess(
            service.index("ExecStart=/usr/bin/env %h/.local/bin/twill ingest"),
            service.index("ExecStart=/usr/bin/env %h/.local/bin/twill detect"),
        )

    def test_weekly_digest_timer_is_persistent_and_orders_the_pipeline(self):
        self.assertEqual(run_install(self.home).returncode, 0)
        timer = (self.user_units() / "twill-digest.timer").read_text()
        service = (self.user_units() / "twill-digest.service").read_text()

        self.assertIn("OnCalendar=Mon *-*-* 08:00:00", timer)
        self.assertIn("Persistent=true", timer)
        self.assertIn("Unit=twill-digest.service", timer)
        self.assertIn("Type=oneshot", service)
        commands = [
            "ExecStart=/usr/bin/env %h/.local/bin/twill rank",
            "ExecStart=/usr/bin/env %h/.local/bin/twill explain",
            "ExecStart=/usr/bin/env %h/.local/bin/twill digest",
        ]
        positions = [service.index(command) for command in commands]
        self.assertLess(positions[0], positions[1])
        self.assertLess(positions[1], positions[2])

    def test_daily_measure_timer_is_persistent_and_prunes_after_measurement(self):
        self.assertEqual(run_install(self.home).returncode, 0)
        timer = (self.user_units() / "twill-measure.timer").read_text()
        service = (self.user_units() / "twill-measure.service").read_text()

        self.assertIn("OnCalendar=*-*-* 06:00:00", timer)
        self.assertIn("Persistent=true", timer)
        self.assertIn("Unit=twill-measure.service", timer)
        self.assertIn("Type=oneshot", service)
        self.assertLess(
            service.index("ExecStart=/usr/bin/env %h/.local/bin/twill measure"),
            service.index("ExecStart=/usr/bin/env %h/.local/bin/twill prune"),
        )

    def test_installed_timer_commands_honor_the_shared_state_lock(self):
        self.assertEqual(run_install(self.home).returncode, 0)
        service_commands = {
            "twill-ingest.service": ("ingest", "detect"),
            "twill-measure.service": ("measure", "prune"),
            "twill-digest.service": ("rank", "explain", "digest"),
        }
        state = self.home / ".local" / "state" / "twill"

        with StateLock(state):
            for service_name, expected_commands in service_commands.items():
                service = (self.user_units() / service_name).read_text()
                installed_commands = tuple(
                    line.split()[2]
                    for line in service.splitlines()
                    if line.startswith("ExecStart=")
                )
                self.assertEqual(installed_commands, expected_commands)
                for command in installed_commands:
                    result = run_installed(self.home, command)
                    self.assertEqual(result.returncode, 3, result.stderr)
                    self.assertIn("lock held by pid", result.stdout + result.stderr)

    def test_installed_entry_point_runs_from_a_foreign_cwd(self):
        self.assertEqual(run_install(self.home).returncode, 0)
        # A verb, not just --help: the symlink must resolve back to this tree
        # for the sibling-module imports, and digest is the read-only verb
        # that touches neither the config gate nor the state directory.
        result = run_installed(self.home, "digest", "--stdout")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("TWILL digest", result.stdout)

    def test_skeleton_parses_but_still_gates_on_artifacts_root(self):
        self.assertEqual(run_install(self.home).returncode, 0)
        # Valid TOML (a typo'd skeleton would fail to parse here) that names
        # nothing: load_config raises the real startup error, so the skeleton
        # can never silently supply an artifacts_root the operator never chose.
        with self.assertRaises(ConfigError) as raised:
            load_config(self.config(), repo_root=ROOT)
        self.assertIn("artifacts_root", raised.exception.message)
        # And through the installed entry point: startup aborts, nothing runs.
        result = run_installed(self.home, "ingest", "--limit", "1", "--json")
        self.assertEqual(result.returncode, 1)
        self.assertIn("artifacts_root", result.stdout)

    def test_reinstall_keeps_the_config_and_repairs_a_stale_symlink(self):
        self.assertEqual(run_install(self.home).returncode, 0)
        self.config().write_text("artifacts_root = '~/somewhere-else'\n")
        stale = self.home / "stale-twill-target"
        stale.write_text("# not twill\n")
        self.link().unlink()
        self.link().symlink_to(stale)

        result = run_install(self.home)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("keeping existing", result.stdout)
        self.assertEqual(os.path.realpath(self.link()), str(ROOT / "twill"))
        self.assertIn("somewhere-else", self.config().read_text())

    def test_install_refuses_to_replace_a_real_binary(self):
        bin_dir = self.home / ".local" / "bin"
        bin_dir.mkdir(parents=True)
        existing = self.link()
        existing.write_text("#!/bin/sh\n# someone else's twill\n")

        result = run_install(self.home)

        self.assertNotEqual(result.returncode, 0)
        self.assertIn("not a symlink", result.stderr)
        self.assertEqual(
            existing.read_text(), "#!/bin/sh\n# someone else's twill\n"
        )
        self.assertFalse(self.config().exists(), "a refused install lays nothing down")


if __name__ == "__main__":
    unittest.main()
