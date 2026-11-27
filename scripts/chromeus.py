#!/usr/bin/env python3
import argparse
import importlib.util
import json
import os
import pwd
import sys
from pathlib import Path

spec = importlib.util.spec_from_file_location('chromeus_launcher', Path(__file__).resolve().parents[1] / 'launcher.py')
launcher = importlib.util.module_from_spec(spec)
spec.loader.exec_module(launcher)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('action', choices=('ensure', 'setup', 'status'))
    parser.add_argument('--user', default=pwd.getpwuid(os.geteuid()).pw_name)
    parser.add_argument('--port', type=int, default=9222)
    args = parser.parse_args()
    try:
        result = {'ensure': launcher.ensure, 'setup': launcher.setup, 'status': launcher.status}[args.action](args.user, args.port)
        print(json.dumps(result) if isinstance(result, dict) else result)
    except (OSError, KeyError, ValueError, RuntimeError) as error:
        print(f'Chromeus: {error}', file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
