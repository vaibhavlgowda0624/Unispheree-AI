from pathlib import Path
import json
import numpy as np
from ai_service.training.features import NAMES, features
from ai_service.training.fakes import FAMILIES, HARD, generate
from ai_service.training.ranker import sentence_features, summarize
from ai_service.study_tools import trained_ranker
from ai_service.config import ROOT
import random


def test_full_style_vector_is_finite_and_named():
    vector=features('## Python\n- A function is useful.\n- A function is useful.\nprint(42)')
    assert len(NAMES)==len(vector)==19
    assert np.isfinite(vector).all()
    assert vector[NAMES.index('repeated_line_ratio')]>=0


def test_all_fake_families_and_hard_cases():
    fake=generate('A function accepts arguments and returns a value.', 'Python Programming', random.Random(42))
    assert set(fake)==set(FAMILIES)
    assert len(HARD)>=3
    assert all(fake[name].strip() for name in FAMILIES)


def test_saved_models_and_corpus_match_metrics():
    root=ROOT/'ai_service'
    notes=list((root/'data/notes').rglob('*.txt'))
    metrics=json.loads((root/'models/nlp/metrics.json').read_text())
    assert len(notes)==42
    assert all(140<=len(path.read_text(encoding='utf-8').split())<=210 for path in notes)
    assert (root/'models/nlp/ranker.joblib').is_file()
    assert metrics['integrity']['real_sections']==210
    assert metrics['integrity']['fake_sections']==252
    assert metrics['summarizer']['heldout_notes']==8


def test_saved_ranker_predicts_sentence_scores():
    text=('A function accepts arguments and returns a value. '
          'A list is mutable and preserves insertion order. '
          'A dictionary maps keys to values.')
    x=sentence_features(text)
    assert x.shape==(3,7)
    assert len(summarize(trained_ranker(),text,2))==2
