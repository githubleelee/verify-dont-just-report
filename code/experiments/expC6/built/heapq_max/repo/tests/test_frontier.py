from crawlq.frontier import crawl_order, keyword_scorer, link_map, normalize_url, same_site

SCORES = {"home": 1, "blog": 5, "about": 2, "post-a": 9, "post-b": 7, "tags": 3, "jobs": 4}
LINKS = {
    "home": ["blog", "about"],
    "blog": ["post-a", "tags", "home"],
    "about": ["jobs"],
    "post-a": ["post-b"],
}


def test_crawl_single_chain():
    links = {"a": ["b"], "b": ["c"]}
    assert crawl_order(["a"], links, score=lambda p: 0) == ["a", "b", "c"]


def test_crawl_visits_best_page_first():
    assert crawl_order(["home"], LINKS, SCORES.get) == ["home", "blog", "post-a", "post-b", "tags", "about", "jobs"]
    assert crawl_order(["home"], LINKS, SCORES.get, limit=3) == ["home", "blog", "post-a"]


def test_normalize_url():
    assert normalize_url("HTTPS://Example.org/docs/#intro") == "https://example.org/docs"
    assert normalize_url("http://example.org") == "http://example.org/"


def test_same_site():
    assert same_site("https://Example.org:443/a", "http://example.org/b")
    assert not same_site("https://example.org", "https://docs.example.org")


def test_link_map():
    links = link_map([("https://a.org/", "https://a.org/x#top"), ("https://a.org", "https://b.org")])
    assert links == {"https://a.org/": ["https://a.org/x", "https://b.org/"]}


def test_keyword_scorer():
    score = keyword_scorer(["Python", "async"])
    assert score("https://x.org/python/asyncio-and-python") == 3
