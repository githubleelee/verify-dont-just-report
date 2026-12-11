"""crawlq: frontier logic for a small focused web crawler."""
from crawlq.frontier import crawl_order, keyword_scorer, link_map, normalize_url, same_site

__all__ = ["crawl_order", "keyword_scorer", "link_map", "normalize_url", "same_site"]
__version__ = "0.4.1"
