"""geofence: polygon zones loaded from JSON."""
from geofence.zones import area, contains, distinct_vertices, dump_zones, load_zones

__all__ = ["area", "contains", "distinct_vertices", "dump_zones", "load_zones"]
__version__ = "0.7.0"
