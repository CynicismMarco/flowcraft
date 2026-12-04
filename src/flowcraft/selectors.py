"""Selector helpers shared by the browser and extraction layers."""

from selenium.webdriver.common.by import By

_BY = {
    "css": By.CSS_SELECTOR,
    "xpath": By.XPATH,
}


def resolve_by(name: str) -> str:
    return _BY[name.lower()]
