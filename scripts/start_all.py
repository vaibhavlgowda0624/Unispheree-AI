"""Preflight and supervise the three local programs; Ctrl+C stops their process trees."""
import argparse
import importlib.util
import os
from pathlib import Path
import shutil
import socket
import subprocess
import sys
import time
import urllib.request

ROOT = Path(__file__).resolve().parents[1]


def commands(root, python, maven, flutter):
    return {
        'ai': [python, '-m', 'uvicorn', 'ai_service.main:app', '--host', '127.0.0.1', '--port', '8000'],
        'backend': [maven, '-f', str(root / 'backend/pom.xml'), 'spring-boot:run'],
        'app': [flutter, 'run', '-d', 'chrome', '--web-port=3000', '--web-hostname=localhost',
                '--dart-define=API_BASE_URL=' + os.environ.get('API_BASE_URL', 'http://localhost:8080')]
    }


def preflight(root, check_ports=True):
    errors = []
    entries = [('ai_service/main.py', 'P2 AI service'),
               ('backend/src/main/java/com/unisphere/UniSphereApplication.java', 'P4 backend'),
               ('app/lib/main.dart', 'P5 Flutter application'), ('app/web/index.html', 'P5 web platform')]
    for path, phase in entries:
        if not (root / path).is_file():
            errors.append(f'{phase} entry point is not present: {path}')
    for tool in ('java', 'mvn', 'flutter'):
        if not shutil.which(tool):
            errors.append(f'{tool} is not on PATH; install the prerequisite in README.md.')
    if importlib.util.find_spec('uvicorn') is None:
        errors.append('Install AI dependencies in .venv before launching.')
    if not os.environ.get('FIREBASE_PROJECT_ID'):
        errors.append('FIREBASE_PROJECT_ID is missing; configure .env.')
    hosts = [os.environ.get(k) for k in ('FIREBASE_AUTH_EMULATOR_HOST', 'FIRESTORE_EMULATOR_HOST')]
    if bool(hosts[0]) != bool(hosts[1]):
        errors.append('Set both emulator hosts or neither; mixed Firebase modes are not supported.')
    if not any(hosts) and not Path(os.environ.get('GOOGLE_APPLICATION_CREDENTIALS') or '__missing__').is_file():
        errors.append('Cloud mode requires GOOGLE_APPLICATION_CREDENTIALS pointing to an existing file.')
    if check_ports:
        for port in (8000, 8080, 3000):
            with socket.socket() as sock:
                try:
                    sock.bind(('127.0.0.1', port))
                except OSError:
                    errors.append(f'Port {port} is unavailable; stop the existing listener.')
        for host in filter(None, hosts):
            try:
                address, port = host.rsplit(':', 1)
                with socket.create_connection((address, int(port)), timeout=2):
                    pass
            except (OSError, ValueError):
                errors.append('A Firebase emulator is unavailable. Start npm run emulators first.')
    return errors


def wait_ready(process, url, timeout, label):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if process.poll() is not None:
            raise RuntimeError(f'{label} exited; inspect logs/{label}.log.')
        try:
            with urllib.request.urlopen(url, timeout=2) as response:
                if response.status == 200:
                    return
        except (OSError, ValueError):
            pass
        time.sleep(.5)
    raise RuntimeError(f'{label} did not become ready; inspect logs/{label}.log.')


def stop(process):
    if os.name == 'nt':
        subprocess.run(['taskkill', '/PID', str(process.pid), '/T', '/F'],
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                       creationflags=subprocess.CREATE_NO_WINDOW, check=False)
    elif process.poll() is None:
        import signal
        os.killpg(process.pid, signal.SIGTERM)
    try:
        process.wait(timeout=10)
    except subprocess.TimeoutExpired:
        process.kill()
        process.wait()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true', help='Validate readiness without launching anything')
    args = parser.parse_args()
    try:
        from dotenv import load_dotenv
    except ImportError:
        print('Install scripts/requirements.txt in .venv first.', file=sys.stderr)
        return 2
    load_dotenv(ROOT / '.env', override=False)
    errors = preflight(ROOT)
    if errors:
        print('Startup preflight failed; no programs started:\n- ' + '\n- '.join(errors), file=sys.stderr)
        return 2
    if args.check:
        print('Preflight passed; no programs started.')
        return 0
    cmd = commands(ROOT, sys.executable, shutil.which('mvn'), shutil.which('flutter'))
    logs = ROOT / 'logs'
    logs.mkdir(exist_ok=True)
    processes, streams = [], []
    ready = {'ai': 'http://127.0.0.1:8000/health',
             'backend': 'http://127.0.0.1:8080/actuator/health', 'app': 'http://localhost:3000'}
    try:
        for label in ('ai', 'backend', 'app'):
            env = os.environ.copy()
            if label in ('ai', 'app'):
                for key in ('GOOGLE_APPLICATION_CREDENTIALS', 'SEED_DEMO_PASSWORD', 'FIREBASE_WEB_API_KEY',
                            'FIREBASE_AUTH_EMULATOR_HOST', 'FIRESTORE_EMULATOR_HOST'):
                    env.pop(key, None)
            if label == 'app':
                env.pop('GROQ_API_KEY', None)
            stream = (logs / f'{label}.log').open('w', encoding='utf-8')
            streams.append(stream)
            options = {'creationflags': subprocess.CREATE_NO_WINDOW} if os.name == 'nt' else {'start_new_session': True}
            process = subprocess.Popen(cmd[label], cwd=ROOT / 'app' if label == 'app' else ROOT,
                                       env=env, stdin=subprocess.DEVNULL, stdout=stream, stderr=subprocess.STDOUT,
                                       **options)
            processes.append(process)
            wait_ready(process, ready[label], 180, label)
            print(label + ' ready.', flush=True)
        print('UniSphere running at http://localhost:3000. Ctrl+C stops all three programs.', flush=True)
        while all(p.poll() is None for p in processes):
            time.sleep(1)
        raise RuntimeError('A program exited; stopping the stack. See logs/.')
    except KeyboardInterrupt:
        print('Stopping UniSphere.')
        return 0
    except (OSError, RuntimeError) as exc:
        print(str(exc), file=sys.stderr)
        return 1
    finally:
        for process in reversed(processes):
            stop(process)
        for stream in streams:
            stream.close()


if __name__ == '__main__':
    raise SystemExit(main())
