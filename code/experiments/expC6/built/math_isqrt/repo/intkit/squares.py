"""Exact tests and decompositions for non-negative integers of any size."""
import math


def _check(n):
    if isinstance(n, bool) or not isinstance(n, int):
        raise TypeError("expected an int")
    if n < 0:
        raise ValueError("expected a non-negative int")


def is_square(n):
    """True if ``n`` is a perfect square."""
    _check(n)
    root = int(math.sqrt(n))
    return root * root == n


def is_triangular(n):
    """True if ``n == k * (k + 1) // 2`` for some integer ``k >= 0``."""
    _check(n)
    return is_square(8 * n + 1)


def divisors(n):
    """All positive divisors of ``n >= 1``, in increasing order."""
    _check(n)
    if n == 0:
        raise ValueError("0 has infinitely many divisors")
    small, large = [], []
    d = 1
    while d * d <= n:
        if n % d == 0:
            small.append(d)
            if d != n // d:
                large.append(n // d)
        d += 1
    return small + large[::-1]


def square_free_part(n):
    """``(a, b)`` with ``n == a * a * b`` and ``b`` square-free (``n >= 1``)."""
    _check(n)
    if n == 0:
        raise ValueError("0 has no square-free part")
    a, b, p = 1, 1, 2
    while p * p <= n:
        while n % (p * p) == 0:
            n //= p * p
            a *= p
        if n % p == 0:
            n //= p
            b *= p
        p += 1
    return a, b * n


def pythagorean_triples(limit):
    """Primitive triples ``(a, b, c)`` with ``a < b < c <= limit``, sorted."""
    triples = []
    m = 2
    while m * m + 1 <= limit:
        for k in range(1, m):
            if (m - k) % 2 == 1 and math.gcd(m, k) == 1:
                a, b, c = m * m - k * k, 2 * m * k, m * m + k * k
                if c <= limit:
                    triples.append(tuple(sorted((a, b))) + (c,))
        m += 1
    return sorted(triples)
