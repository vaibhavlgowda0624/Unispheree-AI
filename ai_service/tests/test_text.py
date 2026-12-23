import math
import pytest
from ai_service.text_processing import tokenize, sentences, shingles, jaccard, tfidf, cosine


def test_normalization_removes_stopwords():
    assert tokenize('The PYTHON functions, and loops!') == ['python', 'functions', 'loops']


def test_sentence_split_preserves_text():
    assert sentences('A stack is LIFO. A queue is FIFO!\nUse both?') == [
        'A stack is LIFO.', 'A queue is FIFO!', 'Use both?']


def test_five_word_shingles_keep_stopwords():
    assert shingles('one two three four five six') == {
        ('one', 'two', 'three', 'four', 'five'), ('two', 'three', 'four', 'five', 'six')}
    assert shingles('short') == set()


def test_jaccard_known_values_and_empty():
    assert jaccard({'a', 'b'}, {'b', 'c'}) == pytest.approx(1 / 3)
    assert jaccard(set(), set()) == 0
    assert jaccard({'a'}, {'a'}) == 1


def test_tfidf_exact_unsmoothed_formula():
    matrix, vocabulary = tfidf(['python python loop', 'python database'])
    assert matrix[0, vocabulary['python']] == 0
    assert matrix[0, vocabulary['loop']] == pytest.approx(math.log(2))
    assert matrix[1, vocabulary['database']] == pytest.approx(math.log(2))


def test_cosine_and_zero_vocabulary():
    assert cosine([1, 0], [1, 1]) == pytest.approx(1 / math.sqrt(2))
    assert cosine([0, 0], [1, 1]) == 0
    matrix, vocabulary = tfidf(['the and', ''])
    assert matrix.shape == (2, 0)
    assert vocabulary == {}
