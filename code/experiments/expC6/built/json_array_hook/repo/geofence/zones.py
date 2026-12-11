"""Zones are polygons given as lists of ``[x, y]`` vertices.

A zone file is a JSON object mapping zone names to zone records::

    {"depot": {"vertices": [[0, 0], [4, 0], [4, 3], [0, 3]], "tags": ["night"]}}

Loaded zones are immutable: every JSON array becomes a tuple, so vertices
can be put in sets or used as dictionary keys.
"""
import json


def _freeze_lists(obj):
    return {key: tuple(value) if isinstance(value, list) else value for key, value in obj.items()}


def load_zones(text):
    """Parse a zone file; returns ``{name: record}`` with arrays as tuples."""
    zones = json.loads(text, object_hook=_freeze_lists)
    for name, zone in zones.items():
        if len(zone.get("vertices", ())) < 3:
            raise ValueError(f"zone {name!r} needs at least three vertices")
    return zones


def dump_zones(zones):
    """Serialize zones back into the zone-file format."""
    return json.dumps(zones, sort_keys=True)


def area(vertices):
    """Area of a simple polygon (shoelace formula)."""
    total = 0.0
    n = len(vertices)
    for i in range(n):
        x1, y1 = vertices[i]
        x2, y2 = vertices[(i + 1) % n]
        total += x1 * y2 - x2 * y1
    return abs(total) / 2.0


def contains(vertices, point):
    """True if ``point`` lies strictly inside the polygon (ray casting)."""
    x, y = point
    inside = False
    n = len(vertices)
    for i in range(n):
        x1, y1 = vertices[i]
        x2, y2 = vertices[(i + 1) % n]
        if (y1 > y) != (y2 > y):
            cross = x1 + (y - y1) * (x2 - x1) / (y2 - y1)
            if x < cross:
                inside = not inside
    return inside


def distinct_vertices(zones):
    """The set of all vertices used by any zone."""
    seen = set()
    for zone in zones.values():
        seen.update(zone["vertices"])
    return seen
