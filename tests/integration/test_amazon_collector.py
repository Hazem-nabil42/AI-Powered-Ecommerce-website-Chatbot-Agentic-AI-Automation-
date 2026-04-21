from apps.scraper.plugins.amazon.collector import AmazonCollector


class FakeResponse:
    status = 200
    text = """
    <div data-asin='B012345678'></div>
    <div data-asin='B012345679'></div>
    """


class FakeFetcher:
    def fetch(self, url, **kwargs):
        return FakeResponse()


def test_amazon_collector_single_page_fetch() -> None:
    collector = AmazonCollector(fetcher=FakeFetcher())
    rows = list(collector.collect_category("electronics", max_pages=1))
    assert len(rows) > 0
    for row in rows:
        assert "asin" in row
        assert "source_url" in row
        assert "latency_ms" in row
