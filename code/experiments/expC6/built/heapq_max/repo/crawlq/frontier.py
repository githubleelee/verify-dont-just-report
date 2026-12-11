"""Best-first crawl frontier.

The crawler keeps a frontier of discovered pages and always fetches next the
page that looks most relevant, i.e. the one with the highest score. Fetching
a page may discover new pages, which join the frontier.
"""
import heapq
import itertools
from urllib.parse import urlsplit, urlunsplit


def normalize_url(url):
    """Lower-case scheme and host, drop the fragment and a trailing ``/`` on the path."""
    parts = urlsplit(url)
    path = parts.path.rstrip("/") or "/"
    return urlunsplit((parts.scheme.lower(), parts.netloc.lower(), path, parts.query, ""))


def same_site(a, b):
    """True if both URLs have the same host (ignoring case and port)."""
    return urlsplit(a).hostname == urlsplit(b).hostname


def link_map(pairs):
    """``{page: [linked pages]}`` from ``(source, target)`` pairs, URLs normalized."""
    links = {}
    for source, target in pairs:
        links.setdefault(normalize_url(source), []).append(normalize_url(target))
    return links


def keyword_scorer(keywords):
    """A ``score(url)`` function counting how many ``keywords`` occur in the URL."""
    words = [k.lower() for k in keywords]

    def score(url):
        text = url.lower()
        return sum(text.count(w) for w in words)

    return score


def crawl_order(seeds, links, score, limit=None):
    """Pages in the order a best-first crawl visits them.

    The crawl starts from ``seeds``; ``links`` maps a page to the pages it
    links to. Each step visits the not yet visited page with the highest
    ``score(page)`` among all pages discovered so far. Every page is visited
    at most once; the crawl stops after ``limit`` pages when it is given.
    """
    tie = itertools.count()
    frontier = []
    seen = set()

    def discover(page):
        if page not in seen:
            seen.add(page)
            heapq.heappush(frontier, (score(page), next(tie), page))

    for page in seeds:
        discover(page)
    order = []
    while frontier and (limit is None or len(order) < limit):
        _, _, page = heapq.heappop(frontier)
        order.append(page)
        for target in links.get(page, ()):
            discover(target)
    return order
