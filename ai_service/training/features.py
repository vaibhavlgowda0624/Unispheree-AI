"""Nineteen transparent style measurements for the integrity classifier."""
from collections import Counter
import re
import numpy as np
from sklearn.base import BaseEstimator, TransformerMixin
from ai_service.text_processing import sentences, tokenize

NAMES = ('avg_sentence_length', 'sentence_length_variance', 'punctuation_ratio',
         'uppercase_ratio', 'digit_ratio', 'type_token_ratio', 'hapax_ratio',
         'repeated_line_ratio', 'repeated_trigram_ratio', 'avg_word_length',
         'stop_word_ratio', 'non_alpha_ratio', 'long_token_ratio', 'newline_density',
         'bullet_density', 'heading_density', 'code_symbol_ratio',
         'avg_syllables_per_word', 'max_word_repetition')


def features(text):
    words = tokenize(text, remove_stopwords=False)
    meaningful = tokenize(text)
    n = max(1, len(text)); w = max(1, len(words))
    spans = [len(tokenize(s, False)) for s in sentences(text)]
    counts = Counter(words)
    lines = [s.strip() for s in text.splitlines() if s.strip()]
    trigrams = list(zip(words, words[1:], words[2:]))
    vowels = re.compile(r'[aeiouy]+')
    return np.array([
        float(np.mean(spans)) if spans else 0,
        float(np.var(spans)) if spans else 0,
        sum(c in '.,;:!?' for c in text)/n,
        sum(c.isupper() for c in text)/n,
        sum(c.isdigit() for c in text)/n,
        len(counts)/w,
        sum(v == 1 for v in counts.values())/w,
        1-len(set(lines))/max(1,len(lines)),
        1-len(set(trigrams))/max(1,len(trigrams)),
        sum(map(len,words))/w,
        1-len(meaningful)/w,
        sum(not c.isalpha() for c in text)/n,
        sum(len(t)>12 for t in words)/w,
        text.count('\n')/n,
        sum(bool(re.match(r'^[-*•]\s',s)) for s in lines)/max(1,len(lines)),
        sum(bool(re.match(r'^#{1,4}\s|^[A-Z][A-Z ]+:',s)) for s in lines)/max(1,len(lines)),
        sum(c in '{}[]();=<>_' for c in text)/n,
        sum(max(1,len(vowels.findall(t))) for t in words)/w,
        max(counts.values(),default=0)/w,
    ], dtype=float)


class StyleFeatures(BaseEstimator, TransformerMixin):
    def fit(self, texts, y=None):
        return self

    def transform(self, texts):
        return np.vstack([features(text) for text in texts])
