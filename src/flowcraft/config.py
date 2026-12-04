"""Crawl configuration loaded from YAML."""

from dataclasses import dataclass, field, replace
from pathlib import Path
from typing import Any

import yaml


class ConfigError(ValueError):
    """Raised when a crawl configuration is missing or invalid."""


_SUPPORTED_BY = {"css", "xpath"}


def _check_by(value: str, context: str) -> None:
    if value not in _SUPPORTED_BY:
        raise ConfigError(f"{context} 的 by 只支持 css 或 xpath，当前为: {value}")


def _require_string(mapping: dict, key: str, context: str) -> str:
    value = mapping.get(key)
    if not isinstance(value, str) or not value.strip():
        raise ConfigError(f"{context}.{key} 必须是非空字符串")
    return value.strip()


def _require_mapping(value: Any, context: str) -> dict:
    if not isinstance(value, dict):
        raise ConfigError(f"{context} 必须是对象")
    return value


@dataclass(frozen=True)
class FieldSpec:
    selector: str
    by: str = "css"
    attr: str = "text"
    many: bool = False

    def __post_init__(self) -> None:
        if not self.selector.strip():
            raise ConfigError("字段 selector 不能为空")
        _check_by(self.by, "字段")
        if not self.attr:
            raise ConfigError("字段 attr 不能为空")


@dataclass(frozen=True)
class ItemSpec:
    selector: str
    fields: dict[str, FieldSpec]
    by: str = "css"

    def __post_init__(self) -> None:
        if not self.selector.strip():
            raise ConfigError("item.selector 不能为空")
        _check_by(self.by, "item")
        if not self.fields:
            raise ConfigError("item.fields 至少要配置一个字段")


@dataclass(frozen=True)
class PageSpec:
    next_selector: str | None = None
    next_by: str = "css"
    wait_selector: str | None = None
    wait_by: str = "css"
    url_template: str | None = None

    def __post_init__(self) -> None:
        _check_by(self.next_by, "page.next")
        _check_by(self.wait_by, "page.wait")
        if self.next_selector is not None and not self.next_selector.strip():
            raise ConfigError("page.next_selector 不能为空字符串")
        if self.next_selector and self.url_template:
            raise ConfigError("page.next_selector 与 page.url_template 不能同时配置")
        if self.url_template is not None and "{page}" not in self.url_template:
            raise ConfigError("page.url_template 必须包含 {page} 占位符")


@dataclass(frozen=True)
class CrawlConfig:
    name: str
    start_url: str
    item: ItemSpec
    page: PageSpec = field(default_factory=PageSpec)
    max_pages: int = 1
    delay_seconds: float = 0.0
    wait_timeout_seconds: float = 15.0
    output: Path = Path("data/output.jsonl")
    headless: bool = True
    download_dir: Path | None = None

    def __post_init__(self) -> None:
        if not self.name.strip():
            raise ConfigError("name 不能为空")
        if not self.start_url.strip():
            raise ConfigError("start_url 不能为空")
        if not isinstance(self.max_pages, int) or not 1 <= self.max_pages <= 1000:
            raise ConfigError("max_pages 必须在 1 到 1000 之间")
        if not 0 <= self.delay_seconds <= 60:
            raise ConfigError("delay_seconds 必须在 0 到 60 之间")
        if not 1 <= self.wait_timeout_seconds <= 120:
            raise ConfigError("wait_timeout_seconds 必须在 1 到 120 之间")


def load_config(path: str | Path) -> CrawlConfig:
    config_path = Path(path)
    if not config_path.is_file():
        raise ConfigError(f"配置文件不存在: {config_path}")

    try:
        raw = yaml.safe_load(config_path.read_text(encoding="utf-8"))
    except yaml.YAMLError as exc:
        raise ConfigError(f"YAML 解析失败: {exc}") from exc

    data = _require_mapping(raw, "配置文件")
    name = _require_string(data, "name", "配置")
    start_url = _require_string(data, "start_url", "配置")

    item_data = _require_mapping(data.get("item"), "item")
    fields_data = _require_mapping(item_data.get("fields"), "item.fields")
    fields: dict[str, FieldSpec] = {}
    for field_name, spec in fields_data.items():
        spec_data = _require_mapping(spec, f"item.fields.{field_name}")
        fields[str(field_name)] = FieldSpec(
            selector=_require_string(spec_data, "selector", f"item.fields.{field_name}"),
            by=str(spec_data.get("by", "css")).lower(),
            attr=str(spec_data.get("attr", "text")),
            many=bool(spec_data.get("many", False)),
        )
    item = ItemSpec(
        selector=_require_string(item_data, "selector", "item"),
        fields=fields,
        by=str(item_data.get("by", "css")).lower(),
    )

    page_data = _require_mapping(data.get("page", {}), "page")
    page = PageSpec(
        next_selector=page_data.get("next_selector"),
        next_by=str(page_data.get("next_by", "css")).lower(),
        wait_selector=page_data.get("wait_selector"),
        wait_by=str(page_data.get("wait_by", "css")).lower(),
        url_template=page_data.get("url_template"),
    )

    download_dir = data.get("download_dir")
    return CrawlConfig(
        name=name,
        start_url=start_url,
        item=item,
        page=page,
        max_pages=int(data.get("max_pages", 1)),
        delay_seconds=float(data.get("delay_seconds", 0.0)),
        wait_timeout_seconds=float(data.get("wait_timeout_seconds", 15.0)),
        output=Path(str(data.get("output", "data/output.jsonl"))),
        headless=bool(data.get("headless", True)),
        download_dir=Path(str(download_dir)) if download_dir else None,
    )


def with_overrides(config: CrawlConfig, **overrides: Any) -> CrawlConfig:
    """Return a copy with only the provided overrides applied."""
    changes = {key: value for key, value in overrides.items() if value is not None}
    return replace(config, **changes)


def config_summary(config: CrawlConfig) -> dict:
    return {
        "name": config.name,
        "start_url": config.start_url,
        "max_pages": config.max_pages,
        "delay_seconds": config.delay_seconds,
        "wait_timeout_seconds": config.wait_timeout_seconds,
        "headless": config.headless,
        "output": str(config.output),
        "download_dir": str(config.download_dir) if config.download_dir else None,
        "page": {
            "url_template": config.page.url_template,
            "next_selector": config.page.next_selector,
            "wait_selector": config.page.wait_selector,
        },
        "item": {
            "selector": config.item.selector,
            "fields": {
                name: {
                    "selector": spec.selector,
                    "by": spec.by,
                    "attr": spec.attr,
                    "many": spec.many,
                }
                for name, spec in config.item.fields.items()
            },
        },
    }
