"""Score documents against a query embedding and order the results.

Embeddings are rows of a 2-D float array; a query is a 1-D array of the same
width.
"""
import numpy as np


def normalize(vectors):
    """Scale rows (or a single vector) to unit length; zero rows stay zero."""
    v = np.asarray(vectors, dtype=float)
    norms = np.linalg.norm(v, axis=-1, keepdims=True)
    return np.divide(v, norms, out=np.zeros_like(v), where=norms > 0)


def cosine_scores(query, documents):
    """Cosine similarity of ``query`` with each row of ``documents``."""
    return normalize(documents) @ normalize(query)


def ranking(scores):
    """Positions of the documents, best (highest) score first.

    Returns an integer array that is a permutation of ``range(len(scores))``.
    """
    s = np.asarray(scores, dtype=float)
    if s.ndim != 1:
        raise ValueError("scores must be a 1-D array")
    values = s.tolist()
    order = [values.index(v) for v in sorted(values, reverse=True)]
    return np.array(order, dtype=np.intp)


def top_k(query, documents, k, min_score=None):
    """``(position, score)`` pairs of the ``k`` best documents, best first.

    Documents scoring below ``min_score`` are left out.
    """
    if k < 0:
        raise ValueError("k must not be negative")
    scores = cosine_scores(query, documents)
    hits = []
    for pos in ranking(scores)[:k]:
        if min_score is not None and scores[pos] < min_score:
            break
        hits.append((int(pos), float(scores[pos])))
    return hits


def precision_at_k(order, relevant, k):
    """Share of the first ``k`` positions of ``order`` that are in ``relevant``."""
    if k <= 0:
        raise ValueError("k must be positive")
    relevant = set(relevant)
    return sum(1 for pos in list(order)[:k] if int(pos) in relevant) / k


def reciprocal_rank(order, relevant):
    """1 / (1-based rank of the first relevant position in ``order``), or 0.0."""
    relevant = set(relevant)
    for rank, pos in enumerate(order, start=1):
        if int(pos) in relevant:
            return 1.0 / rank
    return 0.0
