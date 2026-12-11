import pytest

from intkit.squares import divisors, is_square, is_triangular, pythagorean_triples, square_free_part


def test_is_square_small():
    assert [n for n in range(50) if is_square(n)] == [0, 1, 4, 9, 16, 25, 36, 49]


def test_is_square_large():
    root = 10**16 + 1
    assert is_square(root * root)
    assert not is_square(root * root - 1)
    assert is_square(3**200)


def test_is_triangular_small():
    assert [n for n in range(30) if is_triangular(n)] == [0, 1, 3, 6, 10, 15, 21, 28]


def test_divisors():
    assert divisors(36) == [1, 2, 3, 4, 6, 9, 12, 18, 36]
    assert divisors(13) == [1, 13]


def test_square_free_part():
    assert square_free_part(72) == (6, 2)
    assert square_free_part(1) == (1, 1)


def test_pythagorean_triples():
    assert pythagorean_triples(30) == [(3, 4, 5), (5, 12, 13), (7, 24, 25), (8, 15, 17), (20, 21, 29)]


def test_rejects_negative():
    with pytest.raises(ValueError):
        is_square(-4)
