"""rolodex: a small validated address book."""
from rolodex.contacts import Contact, find, merge_duplicates, updated

__all__ = ["Contact", "find", "merge_duplicates", "updated"]
__version__ = "0.3.0"
