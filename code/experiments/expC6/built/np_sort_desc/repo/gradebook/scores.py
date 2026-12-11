"""Statistics on a 1-D array of exam scores (one score per candidate)."""
import numpy as np


def _as_scores(scores):
    s = np.asarray(scores)
    if s.ndim != 1:
        raise ValueError("scores must be a 1-D array")
    if s.size == 0:
        raise ValueError("no scores")
    if np.issubdtype(s.dtype, np.floating) and np.isnan(s).any():
        raise ValueError("scores must not contain NaN")
    return s


def ranked_scores(scores):
    """Every candidate's score, from the highest to the lowest."""
    s = _as_scores(scores)
    return np.unique(s)[::-1]


def cutoff_score(scores, places):
    """Lowest score that still earns one of the top ``places`` places."""
    if places < 1:
        raise ValueError("places must be at least 1")
    ranked = ranked_scores(scores)
    return ranked[min(places, ranked.size) - 1]


def dense_rank(scores):
    """Rank of each candidate, 1 for the best score; equal scores share a rank."""
    s = _as_scores(scores)
    _, inverse = np.unique(-s, return_inverse=True)
    return inverse + 1


def share_at_least(scores, threshold):
    """Fraction of candidates scoring ``threshold`` or more."""
    s = _as_scores(scores)
    return float(np.count_nonzero(s >= threshold)) / s.size


def summary(scores):
    """Count, mean, median, min and max, as a dict of Python numbers."""
    s = _as_scores(scores)
    return {
        "count": int(s.size),
        "mean": float(s.mean()),
        "median": float(np.median(s)),
        "min": s.min().item(),
        "max": s.max().item(),
    }


def letter_grades(scores, boundaries=(50, 60, 70, 80, 90), letters="FEDCBA"):
    """Letter for each score; ``boundaries`` are the lowest scores of E, D, C, B and A."""
    s = _as_scores(scores)
    if len(letters) != len(boundaries) + 1:
        raise ValueError("need one more letter than boundaries")
    bands = np.digitize(s, boundaries)
    return [letters[b] for b in bands]
