"""需要真实浏览器与外网的集成用例，默认被排除，运行 pytest -m integration 执行。"""

from pathlib import Path

import pytest
from selenium.common.exceptions import WebDriverException

from flowcraft.browser import BrowserSession
from flowcraft.config import load_config, with_overrides
from flowcraft.runner import CrawlRunner

EXAMPLES = Path(__file__).resolve().parents[1] / "examples"


@pytest.mark.integration
def test_crawl_public_demo_site(tmp_path):
    config = with_overrides(
        load_config(EXAMPLES / "quotes.yaml"),
        max_pages=1,
        delay_seconds=0,
        output=tmp_path / "quotes.jsonl",
    )

    try:
        with BrowserSession.launch(headless=True) as browser:
            result = CrawlRunner(browser, config).run()
    except WebDriverException as exc:
        pytest.skip(f"本机无法启动 Chrome 或访问示例站点: {exc}")

    assert result.pages == 1
    assert result.items >= 1
    assert (tmp_path / "quotes.jsonl").is_file()
