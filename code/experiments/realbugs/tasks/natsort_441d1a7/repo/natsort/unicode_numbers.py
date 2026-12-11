"""Decimal characters recognized as digits by Unicode."""

import sys

decimal_chars = [chr(i) for i in range(sys.maxunicode + 1) if chr(i).isdecimal()]
