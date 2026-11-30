import os
import socket
import tempfile
import subprocess
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

from gdotest.TestUtil import GDOTestCase
from gdo.mira_chromeus import launcher


class LauncherTest(GDOTestCase):
    def test_standalone_script_has_no_pygdo_dependency(self):
        script = Path(__file__).resolve().parents[1] / 'scripts/chromeus.py'
        result = subprocess.run(['/usr/bin/python3', str(script), '--help'],
                                capture_output=True, text=True, timeout=5)
        self.assertEqual(0, result.returncode, result.stderr)
        self.assertIn('ensure', result.stdout)

    def test_setup_is_idempotent_and_preserves_other_launcher(self):
        with tempfile.TemporaryDirectory() as directory:
            account = SimpleNamespace(pw_dir=directory)
            with patch.object(launcher, 'desktop_account', return_value=account):
                self.assertIn('created', launcher.setup('alice'))
                path = launcher.launcher_path(directory)
                saved = path.read_text()
                self.assertIn('already', launcher.setup('alice'))
                self.assertEqual(saved, path.read_text())
                path.write_text('[Desktop Entry]\nExec=chromium --custom %U\n')
                with self.assertRaises(RuntimeError):
                    launcher.setup('alice')
                self.assertEqual('[Desktop Entry]\nExec=chromium --custom %U\n', path.read_text())

    def test_existing_running_browser_is_not_restarted(self):
        account = SimpleNamespace(pw_uid=1000)
        with patch.object(launcher, 'desktop_account', return_value=account), \
             patch.object(launcher, 'endpoint_status', return_value=False), \
             patch.object(launcher, 'browser_running', return_value=True), \
             patch.object(launcher.subprocess, 'Popen') as start:
            with self.assertRaisesRegex(RuntimeError, 'running without'):
                launcher.ensure('alice')
        start.assert_not_called()

    def test_responsive_socket_is_not_reported_as_ready(self):
        with patch.object(launcher, 'desktop_account', return_value=SimpleNamespace(pw_uid=1000)), \
             patch.object(launcher, 'endpoint_status', return_value=True), \
             patch.object(launcher.subprocess, 'Popen') as start:
            self.assertIn('verify inspection', launcher.ensure('alice'))
        start.assert_not_called()

    def test_start_when_absent_is_only_a_request(self):
        with patch.object(launcher, 'desktop_account', return_value=SimpleNamespace(pw_uid=1000)), \
             patch.object(launcher, 'endpoint_status', return_value=False), \
             patch.object(launcher, 'browser_running', return_value=False), \
             patch.dict(launcher.os.environ, {'DISPLAY': ':0'}), \
             patch.object(launcher.subprocess, 'Popen') as start:
            self.assertIn('verify', launcher.ensure('alice'))
        self.assertIn('--remote-debugging-port=9222', start.call_args.args[0])
        self.assertIn('--remote-debugging-address=127.0.0.1', start.call_args.args[0])

    def test_shell_launch_attaches_to_desktop_audio_session_without_overrides(self):
        with tempfile.TemporaryDirectory() as directory, \
             socket.socket(socket.AF_UNIX) as pulse, socket.socket(socket.AF_UNIX) as bus:
            runtime = Path(directory)
            (runtime / 'pulse').mkdir()
            pulse.bind(str(runtime / 'pulse/native'))
            bus.bind(str(runtime / 'bus'))
            with patch.object(launcher, 'Path', return_value=runtime), patch.dict(os.environ, {}, clear=True):
                env = launcher.desktop_environment(os.getuid())
                self.assertEqual(str(runtime), env['XDG_RUNTIME_DIR'])
                self.assertEqual(f'unix:{runtime}/pulse/native', env['PULSE_SERVER'])
                self.assertEqual(f'unix:path={runtime}/bus', env['DBUS_SESSION_BUS_ADDRESS'])
                with patch.dict(os.environ, {'PULSE_SERVER': 'unix:/custom'}):
                    self.assertEqual('unix:/custom', launcher.desktop_environment(os.getuid())['PULSE_SERVER'])

    def test_requires_selected_nonroot_desktop_user(self):
        with patch.object(launcher.pwd, 'getpwnam', return_value=SimpleNamespace(pw_uid=0)):
            with self.assertRaises(RuntimeError):
                launcher.desktop_account('root')

    def test_other_user_status_does_not_require_account_switch(self):
        with tempfile.TemporaryDirectory() as directory, \
             patch.object(launcher.pwd, 'getpwnam', return_value=SimpleNamespace(pw_uid=123, pw_dir=directory)), \
             patch.object(launcher, 'endpoint_status', return_value=True), \
             patch.object(launcher, 'inspection_status', return_value=False), \
             patch.object(launcher, 'browser_running', return_value=True):
            self.assertEqual({'launcher': False, 'running': True, 'endpoint': True, 'inspection': False},
                             launcher.status('alice'))
