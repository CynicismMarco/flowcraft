"""Crawl orchestration and JSONL output."""

import json
import logging
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Protocol

from flowcraft.config import CrawlConfig
from flowcraft.extract import extract_item
from flowcraft.paginate import page_urls

logger = logging.getLogger(__name__)


class BrowserLike(Protocol):
    def open(self, url: str) -> None:
        ...

    def wait_for(self, selector: str, by: str = "css", timeout: float = 15.0) -> None:
        ...

    def find_all(self, selector: str, by: str = "css") -> list:
        ...

    def click_and_wait(
        self,
        selector: str,
        wait_selector: str,
        by: str = "css",
        wait_by: str = "css",
        timeout: float = 15.0,
    ) -> bool:
        ...


@dataclass(frozen=True)
class CrawlResult:
    pages: int
    items: int
    output: Path


class CrawlRunner:
    def __init__(
        self,
        browser: BrowserLike,
        config: CrawlConfig,
        output_path: Path | None = None,
    ) -> None:
        self._browser = browser
        self._config = config
        self._output = Path(output_path) if output_path else config.output

    def run(self) -> CrawlResult:
        self._output.parent.mkdir(parents=True, exist_ok=True)
        pages = 0
        items = 0

        with self._output.open("w", encoding="utf-8") as handle:
            if self._config.page.url_template:
                for url in page_urls(
                    self._config.start_url,
                    self._config.page.url_template,
                    self._config.max_pages,
                ):
                    self._browser.open(url)
                    self._wait_for_items()
                    pages += 1
                    items += self._write_page(handle)
                    self._pause()
            elif self._config.page.next_selector:
                self._browser.open(self._config.start_url)
                for page_index in range(self._config.max_pages):
                    self._wait_for_items()
                    pages += 1
                    items += self._write_page(handle)
                    if page_index + 1 >= self._config.max_pages:
                        break
                    if not self._browser.click_and_wait(
                        self._config.page.next_selector,
                        self._wait_selector(),
                        by=self._config.page.next_by,
                        wait_by=self._wait_by(),
                        timeout=self._config.wait_timeout_seconds,
                    ):
                        break
                    self._pause()
            else:
                self._browser.open(self._config.start_url)
                self._wait_for_items()
                pages = 1
                items = self._write_page(handle)

        logger.info("crawl finished: pages=%s items=%s output=%s", pages, items, self._output)
        return CrawlResult(pages=pages, items=items, output=self._output)

    def _write_page(self, handle: Any) -> int:
        elements = self._browser.find_all(self._config.item.selector, self._config.item.by)
        for element in elements:
            record = extract_item(element, self._config.item)
            handle.write(json.dumps(record, ensure_ascii=False) + "\n")
        return len(elements)

    def _wait_for_items(self) -> None:
        self._browser.wait_for(
            self._wait_selector(),
            by=self._wait_by(),
            timeout=self._config.wait_timeout_seconds,
        )

    def _wait_selector(self) -> str:
        return self._config.page.wait_selector or self._config.item.selector

    def _wait_by(self) -> str:
        if self._config.page.wait_selector:
            return self._config.page.wait_by
        return self._config.item.by

    def _pause(self) -> None:
        if self._config.delay_seconds:
            time.sleep(self._config.delay_seconds)
