"""Offline P1 checks. Emulator tests are a separate, explicit integration command."""
import ast
import json
from pathlib import Path
import subprocess
import sys
import tomllib
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]


def main():
    try:
        import yaml
        required = ['.env.example', '.gitignore', '.firebaserc', 'firebase.json',
                    'firestore.rules', 'firestore.indexes.json', 'package.json', 'package-lock.json',
                    'START_ALL.bat', 'README.md', 'docs/FIREBASE_SETUP.md', 'docs/DATA_MODEL.md',
                    'docs/PHASES.md', 'docs/P1_PLAN.md', 'app/pubspec.yaml', 'app/analysis_options.yaml',
                    'backend/pom.xml', 'backend/src/main/resources/application.yml',
                    'ai_service/pyproject.toml', 'scripts/seed.py', 'scripts/start_all.py']
        for path in required:
            if not (ROOT / path).is_file():
                raise ValueError('Missing deliverable: ' + path)
        for path in ['.firebaserc', 'firebase.json', 'firestore.indexes.json', 'package.json',
                     'package-lock.json', 'config/platform.json']:
            json.loads((ROOT / path).read_text(encoding='utf-8'))
        for path in ['app/pubspec.yaml', 'app/analysis_options.yaml', 'backend/src/main/resources/application.yml']:
            yaml.safe_load((ROOT / path).read_text(encoding='utf-8'))
        tomllib.loads((ROOT / 'ai_service/pyproject.toml').read_text(encoding='utf-8'))
        ET.parse(ROOT / 'backend/pom.xml')
        for path in [*(ROOT / 'scripts').glob('*.py'), *(ROOT / 'tests').glob('*.py')]:
            ast.parse(path.read_text(encoding='utf-8'))
        config = json.loads((ROOT / 'config/platform.json').read_text())
        yml = yaml.safe_load((ROOT / 'backend/src/main/resources/application.yml').read_text())['unisphere']
        for key in ['t_match', 't_dup', 't_real_p', 't_susp_p', 't_real_score', 'forced_fake_cap', 'top_n', 'summary_k']:
            default = float(yml[key.replace('_', '-')].split(':')[-1].rstrip('}'))
            if default != config['thresholds'][key]:
                raise ValueError('Threshold drift: ' + key)
        rules = (ROOT / 'firestore.rules').read_text()
        for collection in config['collections']:
            if f'match /{collection}/' not in rules:
                raise ValueError('Missing rules for ' + collection)
        print('PASS: manifests parse, all files exist, thresholds agree, all collections have rules.', flush=True)
        return subprocess.call([sys.executable, '-m', 'unittest', 'discover', '-s', 'tests', '-p', 'test_*.py', '-v'], cwd=ROOT)
    except (ValueError, OSError, ImportError, KeyError) as exc:
        print('P1 verification failed: ' + str(exc), file=sys.stderr)
        return 1


if __name__ == '__main__':
    raise SystemExit(main())
