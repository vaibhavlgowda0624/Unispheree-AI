"""Transparent, unsmoothed TF-IDF and set-based similarity helpers."""
import re
import unicodedata
from collections import Counter
import numpy as np
from scipy.sparse import csr_matrix
from sklearn.feature_extraction.text import ENGLISH_STOP_WORDS

TOKEN = re.compile(r'[^\W_]+(?:[\x27\u2019][^\W_]+)?', re.UNICODE)


def tokenize(text, remove_stopwords=True):
    tokens = TOKEN.findall(unicodedata.normalize('NFKC', text).lower())
    return [t for t in tokens if t not in ENGLISH_STOP_WORDS] if remove_stopwords else tokens


def sentences(text):
    return [s.strip() for s in re.split(r'(?<=[.!?])\s+|[\r\n]+', text) if s.strip()]


def shingles(text, width=5):
    if width < 1:
        raise ValueError('Shingle width must be positive.')
    words = tokenize(text, remove_stopwords=False)
    return {tuple(words[i:i + width]) for i in range(len(words) - width + 1)}


def jaccard(a, b):
    a, b = set(a), set(b)
    return len(a & b) / len(a | b) if a or b else 0.0


def tfidf(documents):
    """Raw count tf * log(N/df); sparse rows, no smoothing or additive IDF."""
    counts = [Counter(tokenize(document)) for document in documents]
    vocabulary = {word: i for i, word in enumerate(sorted({w for c in counts for w in c}))}
    df = Counter(word for count in counts for word in count)
    rows, cols, values = [], [], []
    for row, count in enumerate(counts):
        for word, frequency in count.items():
            weight = frequency * np.log(len(counts) / df[word])
            if weight:
                rows.append(row)
                cols.append(vocabulary[word])
                values.append(weight)
    return csr_matrix((values, (rows, cols)), shape=(len(counts), len(vocabulary)), dtype=float), vocabulary


def cosine(a, b):
    if hasattr(a, 'multiply') and hasattr(b, 'multiply'):
        denominator = np.sqrt(a.multiply(a).sum() * b.multiply(b).sum())
        return float(np.clip(a.multiply(b).sum() / denominator, 0, 1)) if denominator else 0.0
    a, b = np.asarray(a, dtype=float), np.asarray(b, dtype=float)
    denominator = np.linalg.norm(a) * np.linalg.norm(b)
    return float(np.clip(np.dot(a, b) / denominator, 0, 1)) if denominator else 0.0
