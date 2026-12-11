# Source

- Upstream: https://github.com/hynek/structlog
- Fix commit: c44431c (2025-09-11); parent: c44431c^
- License: dual MIT / Apache-2.0 (`LICENSE-MIT`, `LICENSE-APACHE`)
- Upstream files used: `src/structlog/processors.py`, `tests/processors/test_renderers.py`
- Trimmed: `processors.py` reduced to UnicodeEncoder, UnicodeDecoder, TimeStamper, `_make_stamper`, MaybeTimeStamper; licence header and imports of other structlog modules removed; `EventDict` and `WrappedLogger` stubbed as plain aliases. Tests that need time_machine or other structlog modules dropped. See `meta.json` for the full list.
