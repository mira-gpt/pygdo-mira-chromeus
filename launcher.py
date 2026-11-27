"""Prepare a user-owned Chromium launcher and check the local DevTools endpoint."""
import json
import os
import pwd
import shlex
import subprocess
import sys
import urllib.error
import urllib.request
from pathlib import Path


MARKER = '# Managed by pygdo-mira-chromeus'


def desktop_account(user):
    account = pwd.getpwnam(user)
    if account.pw_uid == 0 or account.pw_uid != os.geteuid():
        raise RuntimeError('run setup as the selected non-root desktop user')
    return account


def launcher_path(home):
    return Path(home) / '.local/share/applications/chromium-browser.desktop'


def launcher_matches(content, port):
    for line in content.splitlines():
        if line.startswith('Exec='):
            try:
                args = shlex.split(line[5:])
            except ValueError:
                return False
            return (f'--remote-debugging-port={port}' in args and
                    '--remote-debugging-address=127.0.0.1' in args)
    return False


def setup(user, port=9222):
    account = desktop_account(user)
    if not 1 <= port <= 65535:
        raise ValueError('invalid port')
    path = launcher_path(account.pw_dir)
    if path.exists():
        current = path.read_text(encoding='utf-8')
        if launcher_matches(current, port):
            return 'existing Chromium launcher already has the requested settings'
        raise RuntimeError(f'existing launcher requires manual review: {path}')
    path.parent.mkdir(parents=True, exist_ok=True)
    content = (f'{MARKER}\n[Desktop Entry]\nType=Application\nName=Chromium Web Browser\n'
               f'Exec=chromium --remote-debugging-address=127.0.0.1 --remote-debugging-port={port} %U\n'
               'TryExec=chromium\nTerminal=false\nIcon=chromium\nCategories=Network;WebBrowser;\n'
               'MimeType=text/html;x-scheme-handler/http;x-scheme-handler/https;\n')
    try:
        with path.open('x', encoding='utf-8') as output:
            output.write(content)
    except FileExistsError as error:
        raise RuntimeError('launcher appeared during setup; retry after review') from error
    return f'created {path}; launch Chromium normally to use the setting'


def browser_running(uid):
    result = subprocess.run(['pgrep', '-u', str(uid), '-x', 'chromium'],
                            capture_output=True, text=True, timeout=3)
    if result.returncode not in (0, 1):
        raise RuntimeError('could not inspect Chromium processes')
    return result.returncode == 0


def endpoint_status(port=9222):
    try:
        with urllib.request.urlopen(f'http://127.0.0.1:{port}/json/version', timeout=3) as response:
            version = json.load(response)
        return bool(version.get('Browser') and version.get('webSocketDebuggerUrl', '').startswith('ws://127.0.0.1:'))
    except (OSError, ValueError, TypeError):
        return False


def inspection_status(port=9222):
    inspector = Path(os.environ.get('CHROMEUS_INSPECTOR') or
                     Path.home() / '.codex/skills/chromeus/scripts/inspect_visible.py')
    if not inspector.is_file():
        return False
    try:
        python = os.environ.get('CHROMEUS_INSPECT_PYTHON') or sys.executable
        result = subprocess.run([python, str(inspector), '--cdp-url', f'http://127.0.0.1:{port}', '--list-pages'],
                                capture_output=True, text=True, timeout=8)
        return result.returncode == 0 and isinstance(json.loads(result.stdout).get('pages'), list)
    except (OSError, ValueError, subprocess.TimeoutExpired):
        return False


def status(user, port=9222):
    account = pwd.getpwnam(user)
    path = launcher_path(account.pw_dir)
    try:
        configured = launcher_matches(path.read_text(encoding='utf-8'), port)
    except (OSError, UnicodeError):
        configured = False
    endpoint = endpoint_status(port)
    return {'launcher': configured, 'running': browser_running(account.pw_uid),
            'endpoint': endpoint, 'inspection': inspection_status(port) if endpoint else False}


def ensure(user, port=9222):
    account = desktop_account(user)
    if endpoint_status(port):
        return 'DevTools endpoint responds; verify inspection as the agent user'
    if browser_running(account.pw_uid):
        raise RuntimeError('Chromium is running without a reachable DevTools endpoint; close and reopen it manually')
    if not os.environ.get('DISPLAY') and not os.environ.get('WAYLAND_DISPLAY'):
        raise RuntimeError('no graphical desktop session is configured')
    subprocess.Popen(['chromium', '--remote-debugging-address=127.0.0.1',
                      f'--remote-debugging-port={port}'], start_new_session=True,
                     stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return 'Chromium start requested; verify the DevTools connection'
