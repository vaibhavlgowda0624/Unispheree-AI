"""Read all defaults from the repository's single configuration source."""
import json
from pathlib import Path
from types import MappingProxyType

ROOT = Path(__file__).resolve().parents[1]


class Settings:
    def __init__(self, path=ROOT / 'config/platform.json'):
        data = json.loads(Path(path).read_text(encoding='utf-8'))
        self.thresholds = MappingProxyType(data['thresholds'])
        self.groq = MappingProxyType(data['groq'])
        self.limits = MappingProxyType(data['ai_limits'])
        self.uploads = MappingProxyType(data['uploads'])
        self.subjects = tuple(data['subjects'])
        self.ports = MappingProxyType(data['ports'])
        for key in ('t_match', 't_dup', 'llm_candidate_min', 'llm_duplicate_min'):
            if not 0 <= self.thresholds[key] <= 1:
                raise ValueError(f'Invalid probability threshold: {key}')
        if any(not isinstance(v, int) or v <= 0 for v in self.limits.values()):
            raise ValueError('AI resource limits must be positive integers.')


settings = Settings()
