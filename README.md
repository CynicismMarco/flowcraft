# FlowCraft

配置驱动的浏览器采集工具，外加一组可直接导入 n8n 的通用工作流模板。

FlowCraft 用一份 YAML 描述目标页面、分页方式和字段选择器，然后用 Selenium 打开真实浏览器，逐页抽取数据并写成 JSONL。它适合结构相对稳定的列表页、公开数据目录和内部管理后台的批量采集；n8n 模板则负责定时触发、Webhook 转发和结果推送。

## 特性

- YAML 配置：目标 URL、分页、字段、输出路径和等待时间全部可配置。
- 两种分页模式：URL 模板（`{page}`）或点击“下一页”按钮。
- 字段抽取支持 CSS / XPath、文本或任意 HTML 属性、单值或多值。
- 输出为标准 JSONL，方便后续导入数据库、pandas 或 n8n。
- 内置下载目录配置与下载完成检测。
- 采集逻辑与 Selenium 解耦，核心流程可在没有浏览器的环境里单测。
- 附带 3 个从零编写的通用 n8n 工作流模板，不含任何业务凭据。
- Apache-2.0 许可，GitHub Actions CI。

## 目录结构

```text
flowcraft/
├── examples/
│   └── quotes.yaml               # 公开示例站点配置
├── src/flowcraft/
│   ├── config.py                 # YAML 解析与校验
│   ├── selectors.py              # CSS / XPath 解析
│   ├── extract.py                # 字段抽取
│   ├── paginate.py               # URL 模板分页
│   ├── download.py               # 下载完成检测
│   ├── browser.py                # Selenium 会话封装
│   ├── runner.py                 # 采集编排与 JSONL 输出
│   └── cli.py                    # flowcraft 命令
├── workflows/                    # 通用 n8n 模板
└── tests/
```

## 安装

要求 Python 3.10 及以上，以及本机可用的 Chrome。Selenium 会通过 Selenium Manager 自动准备驱动。

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# Linux/macOS: source .venv/bin/activate
pip install -e ".[dev]"
```

## 快速开始

先校验配置：

```bash
flowcraft validate examples/quotes.yaml
```

再执行采集（示例站点是公开的练习页面）：

```bash
flowcraft crawl examples/quotes.yaml --max-pages 1
```

输出示例：

```json
{"pages": 1, "items": 10, "output": "data/quotes.jsonl"}
```

`data/quotes.jsonl` 中每行一条记录：

```json
{"text": "“The world as we have created it...”", "author": "Albert Einstein", "tags": ["change", "deep-thoughts", "thinking", "world"], "author_link": "/author/Albert-Einstein"}
```

也可以作为模块运行：

```bash
python -m flowcraft crawl examples/quotes.yaml
```

## 配置说明

```yaml
name: quotes-demo                 # 任务名，仅用于日志和校验输出
start_url: https://quotes.toscrape.com/
max_pages: 3                      # 最多采集多少页
delay_seconds: 0.5                # 翻页间隔，避免请求过快
wait_timeout_seconds: 15          # 等待元素出现的超时时间
headless: true                    # 是否使用无头浏览器
output: data/quotes.jsonl         # 输出路径
download_dir: downloads           # 可选，浏览器下载目录
page:
  next_selector: "li.next > a"    # 点击式分页
  wait_selector: ".quote"         # 翻页后等待的元素
item:
  selector: ".quote"              # 单条记录的根节点
  fields:
    text:
      selector: ".text"
    author:
      selector: ".author"
    tags:
      selector: ".tags .tag"
      many: true                  # 返回数组
    author_link:
      selector: "a"
      attr: "href"                # 取属性而不是文本
```

### 分页方式

**URL 模板**：适合页码直接出现在 URL 里的站点。

```yaml
page:
  url_template: https://example.com/list?page={page}
```

**点击下一页**：适合按钮触发的翻页。

```yaml
page:
  next_selector: "a.next"
  wait_selector: ".card"
```

两种方式不能同时配置。都不配置时只采集 `start_url` 一页。

### 字段选项

| 字段 | 默认值 | 说明 |
| --- | --- | --- |
| `selector` | 必填 | CSS 或 XPath 选择器 |
| `by` | `css` | `css` 或 `xpath` |
| `attr` | `text` | `text` 表示取文本，其他值取同名 HTML 属性 |
| `many` | `false` | 为 `true` 时返回数组 |

找不到单值字段时输出 `null`，找不到多值字段时输出 `[]`。

## CLI

```text
flowcraft crawl CONFIG [--output PATH] [--download-dir PATH]
                       [--max-pages N] [--delay SECONDS] [--headless|--no-headless]

flowcraft validate CONFIG
```

`crawl` 会把页数、记录数和输出路径以 JSON 打印到标准输出；配置错误返回 1，浏览器或采集失败返回 2。

## n8n 工作流模板

`workflows/` 下有三个通用模板，导入方式：n8n 右上角菜单 → Import from File。

| 文件 | 用途 | 主要节点 |
| --- | --- | --- |
| `scheduled-http-collect.json` | 每 6 小时拉取一次 API，过滤空数据后写入另一个 API | Schedule Trigger、HTTP Request、Code、IF |
| `webhook-api-enrich.json` | 接收 Webhook，查询外部 API 后同步返回结果 | Webhook、Code、HTTP Request、Respond to Webhook |
| `manual-http-check.json` | 手动触发健康检查并生成摘要，失败自动重试 3 次 | Manual Trigger、HTTP Request、Code |

模板中的 `https://example.com/...` 都是占位地址，导入后替换成自己的服务即可。模板不包含任何凭据，n8n 中的认证信息需要在实例里单独创建。

## 开发与测试

```bash
pip install -e ".[dev]"
pytest
ruff check src tests
```

核心测试不需要浏览器，覆盖配置校验、字段抽取、分页、采集编排、下载检测、CLI 和 n8n JSON 结构。需要真实浏览器的用例标记为 `integration`，默认不执行：

```bash
pytest -m integration
```

## 使用边界

FlowCraft 面向公开页面和已获授权的内部系统。使用前请确认目标站点的 robots.txt、服务条款和访问频率限制；不要用它绕过登录、验证码、付费墙或其他访问控制。项目没有内置反检测、账号池或凭据管理，采集频率请保持克制。

## English Summary

FlowCraft is a config-driven browser crawling toolkit. A YAML file declares the start URL, pagination strategy, item selector, and field mappings; Selenium drives a real Chrome session and writes each page of records to JSONL. The package ships with a CLI (`flowcraft crawl` / `flowcraft validate`), download completion helpers, and three generic n8n workflow templates for scheduled HTTP collection, webhook enrichment, and manual health checks. Core logic is browser-independent and covered by tests; the project is licensed under Apache-2.0.

## License

Copyright 2026 Marco. Licensed under the [Apache License 2.0](LICENSE).
