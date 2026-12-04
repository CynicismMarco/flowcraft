import json

from flowcraft.config import CrawlConfig, FieldSpec, ItemSpec, PageSpec
from flowcraft.runner import CrawlRunner


class FakeElement:
    def __init__(self, text):
        self.text = text

    def find_elements(self, by, value):
        return [FakeElement(self.text)] if value == "h2" else []

    def get_attribute(self, name):
        return None


class FakeBrowser:
    def __init__(self, pages, next_pages=None):
        self.pages = pages
        self.next_pages = next_pages or {}
        self.current_url = None

    def open(self, url):
        self.current_url = url

    def wait_for(self, selector, by="css", timeout=15.0):
        return None

    def find_all(self, selector, by="css"):
        return self.pages.get(self.current_url, {}).get(selector, [])

    def click_and_wait(
        self,
        selector,
        wait_selector,
        by="css",
        wait_by="css",
        timeout=15.0,
    ):
        next_url = self.next_pages.get(self.current_url)
        if not next_url:
            return False
        self.current_url = next_url
        return True


def build_config(tmp_path, page, max_pages=5):
    return CrawlConfig(
        name="demo",
        start_url="https://example.com/1",
        item=ItemSpec(selector=".card", fields={"title": FieldSpec(selector="h2")}),
        page=page,
        max_pages=max_pages,
        delay_seconds=0,
        output=tmp_path / "out.jsonl",
    )


def test_template_pagination_writes_jsonl(tmp_path):
    pages = {
        "https://example.com/page/1": {".card": [FakeElement("one")]},
        "https://example.com/page/2": {".card": [FakeElement("two")]},
    }
    browser = FakeBrowser(pages)
    config = build_config(
        tmp_path,
        PageSpec(url_template="https://example.com/page/{page}"),
        max_pages=2,
    )

    result = CrawlRunner(browser, config).run()

    assert result.pages == 2
    assert result.items == 2
    lines = result.output.read_text(encoding="utf-8").splitlines()
    assert [json.loads(line)["title"] for line in lines] == ["one", "two"]


def test_next_selector_pagination_stops_when_missing(tmp_path):
    pages = {
        "https://example.com/1": {".card": [FakeElement("first")]},
        "https://example.com/2": {".card": [FakeElement("second")]},
    }
    browser = FakeBrowser(
        pages,
        next_pages={"https://example.com/1": "https://example.com/2"},
    )
    config = build_config(
        tmp_path,
        PageSpec(next_selector="a.next", wait_selector=".card"),
        max_pages=10,
    )

    result = CrawlRunner(browser, config).run()

    assert result.pages == 2
    assert result.items == 2
    assert result.output.read_text(encoding="utf-8").count("\n") == 2


def test_single_page_mode(tmp_path):
    browser = FakeBrowser({"https://example.com/1": {".card": [FakeElement("only")]}})
    config = build_config(tmp_path, PageSpec(), max_pages=5)

    result = CrawlRunner(browser, config).run()

    assert result.pages == 1
    assert result.items == 1
