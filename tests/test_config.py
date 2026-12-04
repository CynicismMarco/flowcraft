import pytest

from flowcraft.config import ConfigError, load_config, with_overrides

VALID_CONFIG = """
name: demo
start_url: https://example.com/
max_pages: 2
delay_seconds: 0.1
page:
  url_template: https://example.com/page/{page}
item:
  selector: ".card"
  fields:
    title:
      selector: "h2"
    link:
      selector: "a"
      attr: "href"
    tags:
      selector: ".tag"
      many: true
"""


def write_config(tmp_path, content):
    path = tmp_path / "crawl.yaml"
    path.write_text(content, encoding="utf-8")
    return path


def test_load_valid_config(tmp_path):
    config = load_config(write_config(tmp_path, VALID_CONFIG))

    assert config.name == "demo"
    assert config.max_pages == 2
    assert config.page.url_template == "https://example.com/page/{page}"
    assert config.item.fields["link"].attr == "href"
    assert config.item.fields["tags"].many is True
    assert config.headless is True


def test_missing_item_fields_is_rejected(tmp_path):
    path = write_config(
        tmp_path,
        """
name: broken
start_url: https://example.com/
item:
  selector: ".card"
  fields: {}
""",
    )

    with pytest.raises(ConfigError):
        load_config(path)


def test_url_template_requires_page_placeholder(tmp_path):
    path = write_config(
        tmp_path,
        """
name: broken
start_url: https://example.com/
page:
  url_template: https://example.com/list
item:
  selector: ".card"
  fields:
    title:
      selector: "h2"
""",
    )

    with pytest.raises(ConfigError):
        load_config(path)


def test_pagination_modes_cannot_be_combined(tmp_path):
    path = write_config(
        tmp_path,
        """
name: broken
start_url: https://example.com/
page:
  next_selector: "a.next"
  url_template: https://example.com/page/{page}
item:
  selector: ".card"
  fields:
    title:
      selector: "h2"
""",
    )

    with pytest.raises(ConfigError):
        load_config(path)


def test_invalid_max_pages_is_rejected(tmp_path):
    path = write_config(
        tmp_path,
        """
name: broken
start_url: https://example.com/
max_pages: 0
item:
  selector: ".card"
  fields:
    title:
      selector: "h2"
""",
    )

    with pytest.raises(ConfigError):
        load_config(path)


def test_with_overrides_only_changes_given_values(tmp_path):
    config = load_config(write_config(tmp_path, VALID_CONFIG))

    updated = with_overrides(config, max_pages=5, output=None)

    assert updated.max_pages == 5
    assert updated.output == config.output
    assert updated.start_url == config.start_url
