import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]


def load(name):
    spec = importlib.util.spec_from_file_location(name, ROOT / 'scripts' / (name + '.py'))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class FoundationTests(unittest.TestCase):
    def test_seed_dry_run_is_offline_and_contains_four_roles(self):
        result = subprocess.run([sys.executable, str(ROOT / 'scripts/seed.py'), '--dry-run'],
                                text=True, capture_output=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        data = json.loads(result.stdout)
        self.assertEqual({u['role'] for u in data['users']},
                         {'student', 'faculty', 'admin', 'superadmin'})
        self.assertEqual(len({u['uid'] for u in data['users']}), 4)
        self.assertNotIn('password', result.stdout.lower())
        self.assertTrue(any(d['path'].startswith('doubts/') for d in data['documents']))

    def test_seed_default_cannot_target_cloud(self):
        module = load('seed')
        with self.assertRaises(ValueError):
            module.validate_target('production-campus', False, None, {})
        with self.assertRaises(ValueError):
            module.validate_target('production-campus', True, 'different-project', {})

    def test_seed_rejects_nonlocal_emulator(self):
        module = load('seed')
        with self.assertRaises(ValueError):
            module.validate_target('demo-unisphere-ai', False, None,
                                   {'FIRESTORE_EMULATOR_HOST': 'evil.example:8085'})

    def test_cloud_requires_credentials_and_no_emulator(self):
        module = load('seed')
        with self.assertRaises(ValueError):
            module.validate_target('real-campus', True, 'real-campus', {})
        with self.assertRaises(ValueError):
            module.validate_target('real-campus', True, 'real-campus',
                                   {'FIREBASE_AUTH_EMULATOR_HOST': '127.0.0.1:9099'})

    def test_seed_ids_are_stable(self):
        module = load('seed')
        a = module.build_seed('2026-12-08T00:00:00+00:00')
        b = module.build_seed('2026-12-09T00:00:00+00:00')
        self.assertEqual([d['path'] for d in a['documents']], [d['path'] for d in b['documents']])
        self.assertEqual([u['uid'] for u in a['users']], [u['uid'] for u in b['users']])

    def test_create_only_seed_preserves_existing_data(self):
        module = load('seed')
        class Existing(Exception):
            pass
        class Ref:
            def create(self, data):
                raise Existing()
        self.assertFalse(module.create_document(Ref(), {'role': 'student'}, Existing))

    def test_launcher_is_argument_based_not_shell_interpolation(self):
        module = load('start_all')
        commands = module.commands(ROOT, 'python.exe', 'mvn.cmd', 'flutter.bat')
        self.assertEqual(commands['ai'][0], 'python.exe')
        self.assertIn('ai_service.main:app', commands['ai'])
        self.assertIn('--web-port=3000', commands['app'])

    def test_preflight_detects_unimplemented_services(self):
        module = load('start_all')
        with tempfile.TemporaryDirectory() as directory:
            errors = module.preflight(Path(directory), check_ports=False)
        self.assertTrue(any('P2' in e for e in errors))
        self.assertTrue(any('P4' in e for e in errors))
        self.assertTrue(any('P5' in e for e in errors))

    def test_config_exact_thresholds_and_noncolliding_ports(self):
        cfg = json.loads((ROOT / 'config/platform.json').read_text())
        expected = {'t_match': .40, 't_dup': .50, 't_real_p': .55,
                    't_susp_p': .30, 't_real_score': 55, 'forced_fake_cap': 34,
                    'top_n': 3, 'summary_k': 6}
        for key, value in expected.items():
            self.assertEqual(cfg['thresholds'][key], value)
        ports = list(cfg['ports'].values())
        self.assertEqual(len(ports), len(set(ports)))
        self.assertEqual(len(cfg['subjects']), 6)


if __name__ == '__main__':
    unittest.main()
