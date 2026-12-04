"""Selenium browser session wrapper."""

import logging
from pathlib import Path

from selenium import webdriver
from selenium.common.exceptions import TimeoutException
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait

from flowcraft.selectors import resolve_by

logger = logging.getLogger(__name__)


def build_chrome_options(headless: bool = True, download_dir: Path | None = None):
    options = webdriver.ChromeOptions()
    if headless:
        options.add_argument("--headless=new")
    options.add_argument("--disable-gpu")
    options.add_argument("--window-size=1280,900")

    if download_dir is not None:
        target = Path(download_dir).resolve()
        target.mkdir(parents=True, exist_ok=True)
        options.add_experimental_option(
            "prefs",
            {
                "download.default_directory": str(target),
                "download.prompt_for_download": False,
                "download.directory_upgrade": True,
            },
        )
    return options


class BrowserSession:
    """A thin wrapper that keeps Selenium details out of the crawl runner."""

    def __init__(self, driver) -> None:
        self._driver = driver

    @classmethod
    def launch(
        cls,
        headless: bool = True,
        download_dir: Path | None = None,
        extra_arguments: list[str] | None = None,
    ) -> "BrowserSession":
        options = build_chrome_options(headless=headless, download_dir=download_dir)
        for argument in extra_arguments or []:
            options.add_argument(argument)
        return cls(webdriver.Chrome(options=options))

    def open(self, url: str) -> None:
        self._driver.get(url)

    def wait_for(self, selector: str, by: str = "css", timeout: float = 15.0) -> None:
        WebDriverWait(self._driver, timeout).until(
            EC.presence_of_element_located((resolve_by(by), selector))
        )

    def find_all(self, selector: str, by: str = "css") -> list:
        return self._driver.find_elements(resolve_by(by), selector)

    def click_and_wait(
        self,
        selector: str,
        wait_selector: str,
        by: str = "css",
        wait_by: str = "css",
        timeout: float = 15.0,
    ) -> bool:
        elements = self.find_all(selector, by)
        if not elements:
            return False

        element = elements[0]
        self._driver.execute_script(
            "arguments[0].scrollIntoView({block: 'center'});", element
        )
        element.click()

        try:
            WebDriverWait(self._driver, timeout).until(EC.staleness_of(element))
        except TimeoutException:
            logger.debug("element stayed attached after click; waiting for target selector")

        self.wait_for(wait_selector, wait_by, timeout)
        return True

    def quit(self) -> None:
        self._driver.quit()

    def __enter__(self) -> "BrowserSession":  # noqa: PYI034
        return self

    def __exit__(self, exc_type, exc_value, traceback) -> None:
        self.quit()
