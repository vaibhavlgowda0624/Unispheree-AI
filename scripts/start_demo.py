"""Launch standalone Flutter demo and optional local AI/Groq gateway on Windows."""
import argparse
import importlib.util
import os
from pathlib import Path
import socket
import subprocess
import sys
import time
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parents[1]


def available(port):
    with socket.socket() as probe:
        try:
            probe.bind(('127.0.0.1', port))
            return True
        except OSError:
            return False


def ready(url, process, timeout=120):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if process.poll() is not None:
            return False
        try:
            with urlopen(url, timeout=2) as response:
                return response.status == 200
        except OSError:
            time.sleep(.5)
    return False


def stop(process):
    if os.name == 'nt':
        subprocess.run(['taskkill', '/PID', str(process.pid), '/T', '/F'],
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                       creationflags=subprocess.CREATE_NO_WINDOW, check=False)
    elif process.poll() is None:
        process.terminate()
    try:
        process.wait(timeout=10)
    except subprocess.TimeoutExpired:
        process.kill()
        process.wait()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true', help='Check prerequisites only')
    args = parser.parse_args()
    try:
        from dotenv import load_dotenv
    except ImportError:
        print('Install scripts/requirements.txt first.', file=sys.stderr)
        return 2
    load_dotenv(ROOT / '.env', override=False)
    errors = []
    if not (ROOT / 'app/build/web/index.html').is_file():
        errors.append('Built demo web app is missing; run flutter build web --release --no-wasm-dry-run --dart-define=DEMO_MODE=true in app/.')
    if importlib.util.find_spec('uvicorn') is None:
        errors.append('Install AI dependencies: python -m pip install -e ./ai_service[test]')
    for port in (8000, 3000):
        if not available(port):
            errors.append(f'Port {port} is already in use.')
    if errors:
        print('Demo preflight failed:\n- ' + '\n- '.join(errors), file=sys.stderr)
        return 2
    if args.check:
        print('Demo preflight passed.')
        return 0
    logs = ROOT / 'logs'
    logs.mkdir(exist_ok=True)
    env = os.environ.copy()
    env['DEMO_CORS_ORIGIN'] = 'http://localhost:3000'
    env.pop('GOOGLE_APPLICATION_CREDENTIALS', None)
    env.pop('SEED_DEMO_PASSWORD', None)
    commands = [
        ('ai', [sys.executable, '-m', 'uvicorn', 'ai_service.main:app', '--host', '127.0.0.1', '--port', '8000'], ROOT),
        ('web', [sys.executable, '-m', 'http.server', '3000', '--bind', '127.0.0.1',
                 '--directory', str(ROOT / 'app/build/web')], ROOT),
    ]
    processes, streams = [], []
    try:
        for label, command, cwd in commands:
            stream = (logs / f'demo-{label}.log').open('w', encoding='utf-8')
            streams.append(stream)
            options = {'creationflags': subprocess.CREATE_NO_WINDOW} if os.name == 'nt' else {}
            child = subprocess.Popen(command, cwd=cwd, env=env, stdin=subprocess.DEVNULL,
                                     stdout=stream, stderr=subprocess.STDOUT, **options)
            processes.append(child)
            if not ready('http://127.0.0.1:8000/health' if label == 'ai' else 'http://localhost:3000', child, 30):
                raise RuntimeError(f'{label} did not start; inspect logs/demo-{label}.log')
            print(f'{label} ready.', flush=True)
        print('Demo running at http://localhost:3000. Use a role card to sign in. Ctrl+C stops it.', flush=True)
        while all(child.poll() is None for child in processes):
            time.sleep(1)
        raise RuntimeError('A demo process exited; inspect logs/demo-*.log')
    except KeyboardInterrupt:
        return 0
    except (OSError, RuntimeError) as exc:
        print(str(exc), file=sys.stderr)
        return 1
    finally:
        for child in reversed(processes):
            stop(child)
        for stream in streams:
            stream.close()


if __name__ == '__main__':
    raise SystemExit(main())
