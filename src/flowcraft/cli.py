"""Command line interface for FlowCraft."""

import argparse
import json
import logging
import sys
from pathlib import Path

from flowcraft.browser import BrowserSession
from flowcraft.config import ConfigError, config_summary, load_config, with_overrides
from flowcraft.runner import CrawlRunner


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="flowcraft",
        description="配置驱动的 Selenium 采集工具",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    crawl = subparsers.add_parser("crawl", help="按 YAML 配置执行采集")
    crawl.add_argument("config", help="YAML 配置文件路径")
    crawl.add_argument("--output", help="覆盖输出 JSONL 路径")
    crawl.add_argument("--download-dir", help="覆盖下载目录")
    crawl.add_argument("--max-pages", type=int, help="覆盖最大页数")
    crawl.add_argument("--delay", type=float, help="覆盖翻页间隔秒数")
    crawl.add_argument(
        "--headless",
        action=argparse.BooleanOptionalAction,
        default=None,
        help="是否使用无头浏览器",
    )

    validate = subparsers.add_parser("validate", help="校验并打印配置摘要")
    validate.add_argument("config", help="YAML 配置文件路径")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)

    try:
        config = load_config(args.config)
    except ConfigError as exc:
        print(f"配置错误: {exc}", file=sys.stderr)
        return 1

    if args.command == "validate":
        print(json.dumps(config_summary(config), ensure_ascii=False, indent=2))
        return 0

    try:
        config = with_overrides(
            config,
            output=Path(args.output) if args.output else None,
            download_dir=Path(args.download_dir) if args.download_dir else None,
            max_pages=args.max_pages,
            delay_seconds=args.delay,
            headless=args.headless,
        )
    except ConfigError as exc:
        print(f"配置错误: {exc}", file=sys.stderr)
        return 1

    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s - %(message)s")
    try:
        with BrowserSession.launch(
            headless=config.headless,
            download_dir=config.download_dir,
        ) as browser:
            result = CrawlRunner(browser, config).run()
    except Exception as exc:  # noqa: BLE001 - CLI reports any crawl failure to the user
        print(f"采集失败: {exc}", file=sys.stderr)
        return 2

    print(
        json.dumps(
            {"pages": result.pages, "items": result.items, "output": str(result.output)},
            ensure_ascii=False,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
