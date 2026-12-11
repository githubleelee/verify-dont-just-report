"""tarpack: decide which files go into a source archive."""
from tarpack.select import apply_excludes, exclude, is_hidden, read_ignore_file, top_level

__all__ = ["apply_excludes", "exclude", "is_hidden", "read_ignore_file", "top_level"]
__version__ = "0.6.0"
