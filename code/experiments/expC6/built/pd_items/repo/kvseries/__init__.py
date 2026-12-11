"""kvseries: read and write pandas Series as simple ``key: value`` text."""
from kvseries.textio import from_lines, to_lines, top_entries

__all__ = ["from_lines", "to_lines", "top_entries"]
__version__ = "0.2.7"
