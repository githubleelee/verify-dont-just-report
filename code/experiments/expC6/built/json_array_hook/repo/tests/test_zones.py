import pytest

from geofence.zones import area, contains, distinct_vertices, dump_zones, load_zones

ZONES = """
{
  "depot": {"vertices": [[0, 0], [4, 0], [4, 3], [0, 3]], "tags": ["night", "trucks"]},
  "yard": {"vertices": [[4, 0], [6, 0], [6, 3], [4, 3]], "tags": []}
}
"""


def test_load_zones_tags_are_tuples():
    zones = load_zones(ZONES)
    assert zones["depot"]["tags"] == ("night", "trucks")


def test_load_zones_vertices_are_hashable():
    zones = load_zones(ZONES)
    assert zones["yard"]["vertices"] == ((4, 0), (6, 0), (6, 3), (4, 3))
    assert distinct_vertices(zones) == {(0, 0), (4, 0), (4, 3), (0, 3), (6, 0), (6, 3)}


def test_load_zones_needs_three_vertices():
    with pytest.raises(ValueError, match="line"):
        load_zones('{"line": {"vertices": [[0, 0], [1, 1]]}}')


def test_area():
    assert area([(0, 0), (4, 0), (4, 3), (0, 3)]) == pytest.approx(12.0)


def test_contains():
    square = [(0, 0), (4, 0), (4, 4), (0, 4)]
    assert contains(square, (1, 1))
    assert not contains(square, (5, 1))


def test_dump_zones():
    assert dump_zones({"a": {"tags": ("x",)}}) == '{"a": {"tags": ["x"]}}'
