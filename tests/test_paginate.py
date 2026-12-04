from flowcraft.paginate import page_urls


def test_single_page_without_template():
    assert list(page_urls("https://example.com/", None, 5)) == ["https://example.com/"]


def test_template_pagination():
    urls = list(page_urls("https://example.com/", "https://example.com/page/{page}", 3))

    assert urls == [
        "https://example.com/page/1",
        "https://example.com/page/2",
        "https://example.com/page/3",
    ]
