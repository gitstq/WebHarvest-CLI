<p align="center">
  <img src="https://img.shields.io/badge/version-1.0.0-blue.svg" alt="Version" />
  <img src="https://img.shields.io/badge/python-3.9+-green.svg" alt="Python" />
  <img src="https://img.shields.io/badge/license-MIT-orange.svg" alt="License" />
  <img src="https://img.shields.io/badge/tests-29%20passed-success.svg" alt="Tests" />
</p>

<h1 align="center">🌾 WebHarvest-CLI</h1>

<p align="center">
  <strong>轻量级智能网页结构化数据采集引擎</strong><br/>
  Lightweight Intelligent Web Structured Data Harvesting Engine
</p>

<p align="center">
  <a href="#简体中文">简体中文</a> ·
  <a href="#繁體中文">繁體中文</a> ·
  <a href="#english">English</a>
</p>

---

<a id="简体中文"></a>

## 🎉 项目介绍

**WebHarvest-CLI** 是一款轻量级的智能网页结构化数据采集命令行工具。它的核心亮点在于**内置CSS选择器模糊匹配引擎**——当目标网站改版导致原有选择器失效时，工具能自动通过多种策略（属性模糊匹配、文本内容匹配、DOM结构位置匹配）找到最可能的替代元素，实现**零配置容错**。

### 💡 灵感来源

在网页数据采集领域，最大的痛点不是"如何抓取"，而是"如何让抓取器在网站改版后继续工作"。传统爬虫在目标网站更新HTML结构后立即崩溃，维护成本极高。WebHarvest-CLI 正是为了解决这一问题而诞生——让数据采集规则具备"自适应生存能力"。

### 🌟 自研差异化亮点

| 特性 | WebHarvest-CLI | 传统爬虫工具 |
|------|---------------|-------------|
| 选择器容错 | ✅ 四策略自动回退 | ❌ 选择器失效即崩溃 |
| 依赖数量 | 6个核心依赖 | 通常10+ |
| 安装方式 | pip一行命令 | 复杂环境配置 |
| 输出格式 | JSON/CSV/Markdown/SQLite | 通常仅JSON |
| Schema定义 | 声明式JSON | 编程式代码 |

---

## ✨ 核心特性

- 🧠 **智能选择器引擎** — CSS选择器失效时自动通过属性/文本/结构三策略模糊匹配
- 📊 **声明式Schema** — 用JSON定义提取规则，零代码配置数据提取流程
- 📦 **多格式导出** — 一键导出为 JSON / CSV / Markdown / SQLite
- 🔄 **自动重试** — 内置指数退避重试机制，应对网络波动
- 🛡️ **反检测** — 随机User-Agent轮换、请求延迟控制
- 📋 **内置模板** — 文章/产品/链接提取模板开箱即用
- 🔍 **健康度检测** — 批量检查选择器在目标页面的存活状态
- 📦 **批量采集** — 支持多URL并行抓取与数据提取
- ⚡ **零依赖核心** — 核心引擎仅依赖 httpx + beautifulsoup4
- 🧪 **完整测试** — 29个单元测试全覆盖

---

## 🚀 快速开始

### 环境要求

- **Python** >= 3.9
- **pip** 最新版本

### 安装

```bash
# 从PyPI安装（推荐）
pip install webharvest-cli

# 或从源码安装
git clone https://github.com/gitstq/WebHarvest-CLI.git
cd WebHarvest-CLI
pip install -e .
```

### 基本使用

```bash
# 抓取网页并查看内容
webharvest fetch https://example.com

# 使用CSS选择器提取特定元素
webharvest fetch https://example.com --selector "h1" --attr "text"

# 使用内置模板提取文章
webharvest extract https://news.example.com/article -t article -o article.json

# 使用内置模板提取产品信息
webharvest extract https://shop.example.com/product -t product -f csv

# 使用自定义Schema提取
webharvest extract https://example.com -s my_schema.json -o result.json

# 检查选择器健康度
webharvest check https://example.com "h1.title" ".author" ".content"

# 批量抓取
webharvest batch https://a.com https://b.com https://c.com -s "h1" -o batch.json

# 查看内置模板
webharvest templates
```

---

## 📖 详细使用指南

### 1. fetch 命令 — 网页抓取

```bash
# 基本抓取
webharvest fetch https://example.com -o output.json

# 提取特定元素的文本
webharvest fetch https://example.com -s "h1.title"

# 提取特定元素的属性
webharvest fetch https://example.com -s "img.logo" --attr "src"

# 使用代理
webharvest fetch https://example.com --proxy http://127.0.0.1:7890

# 查看原始HTML
webharvest fetch https://example.com --raw
```

### 2. extract 命令 — 结构化数据提取

```bash
# 使用内置文章模板
webharvest extract https://news.site.com/article-123 -t article

# 使用内置产品模板，导出CSV
webharvest extract https://shop.site.com/product-456 -t product -f csv -o products.csv

# 使用内置链接模板
webharvest extract https://example.com -t links -o links.json

# 使用自定义Schema
webharvest extract https://example.com -s ./my_schema.json -f markdown -o report.md
```

### 3. 自定义Schema编写

创建一个JSON文件定义提取规则：

```json
{
  "name": "my_extractor",
  "description": "自定义提取规则",
  "version": "1.0",
  "root_selector": ".data-container",
  "fields": [
    {
      "name": "title",
      "selector": "h2.title",
      "type": "text",
      "description": "标题"
    },
    {
      "name": "price",
      "selector": ".price",
      "type": "regex",
      "regex": "([\\d,]+\\.?\\d*)",
      "group": 1,
      "description": "价格"
    },
    {
      "name": "image",
      "selector": ".product-img",
      "type": "attr",
      "attr": "src",
      "description": "图片URL"
    },
    {
      "name": "tags",
      "selector": ".tag-item",
      "type": "text",
      "multiple": true,
      "description": "标签列表"
    }
  ]
}
```

**支持的字段类型：**

| 类型 | 说明 | 示例 |
|------|------|------|
| `text` | 提取文本内容 | `{"type": "text"}` |
| `html` | 提取内部HTML | `{"type": "html"}` |
| `attr` | 提取元素属性 | `{"type": "attr", "attr": "href"}` |
| `regex` | 正则表达式提取 | `{"type": "regex", "regex": "(\\d+)", "group": 1}` |
| `list` | 列表数据提取 | `{"type": "list", "item_selector": "li", "children": [...]}` |
| `nested` | 嵌套数据提取 | `{"type": "nested", "children": [...]}` |

### 4. check 命令 — 选择器健康度检测

```bash
# 检查多个选择器在目标页面的匹配状态
webharvest check https://example.com "h1" ".author" ".content" ".tags a"

# 输出示例：
# ┌───────────────┬──────────┬────────┬──────────────────────────────┐
# │ 选择器        │ 状态     │ 置信度 │ 详情                         │
# ├───────────────┼──────────┼────────┼──────────────────────────────┤
# │ h1            │ ✅ 健康  │ 100%   │ 精确匹配成功                 │
# │ .author       │ ✅ 健康  │ 100%   │ 精确匹配成功                 │
# │ .content      │ ⚠️ 容错  │ 72%    │ 模糊匹配成功 (策略: text)    │
# │ .tags a       │ ❌ 失败  │ 0%     │ 所有匹配策略均失败           │
# └───────────────┴──────────┴────────┴──────────────────────────────┘
```

### 5. batch 命令 — 批量采集

```bash
# 批量抓取多个URL
webharvest batch https://site1.com https://site2.com https://site3.com \
  -s "h1" \
  -f csv \
  -o batch_results.csv \
  --delay 2.0
```

---

## 💡 设计思路与迭代规划

### 设计理念

1. **容错优先** — 网页结构变化是常态，选择器失效不应导致整个采集流程崩溃
2. **声明式配置** — 用JSON Schema定义提取规则，而非硬编码，降低维护成本
3. **零依赖核心** — 核心引擎仅依赖 httpx 和 beautifulsoup4，不引入 Selenium/Playwright 等重量级依赖
4. **多格式输出** — 一次采集，多种格式导出，适配不同下游场景

### 技术选型原因

| 技术 | 选型原因 |
|------|---------|
| **httpx** | 现代异步HTTP客户端，API友好，支持HTTP/2 |
| **BeautifulSoup4** | HTML解析事实标准，容错性强，API简洁 |
| **lxml** | 高性能HTML/XML解析后端 |
| **Click** | Python最成熟的CLI框架，装饰器语法优雅 |
| **Rich** | 终端美化输出，表格/进度条/面板一应俱全 |
| **Pydantic** | 数据验证与序列化，类型安全 |

### 后续迭代计划

- [ ] **v1.1** — 添加 JavaScript 渲染支持（可选集成 Playwright）
- [ ] **v1.2** — 添加配置文件热重载和运行时Schema切换
- [ ] **v1.3** — 添加增量采集和去重功能
- [ ] **v2.0** — 添加Web UI管理界面
- [ ] **v2.1** — 添加分布式采集调度支持
- [ ] 接受社区PR，欢迎贡献新模板和功能！

---

## 📦 打包与部署指南

### 从源码安装

```bash
git clone https://github.com/gitstq/WebHarvest-CLI.git
cd WebHarvest-CLI
pip install -r requirements.txt
pip install -e .
```

### 作为库使用

```python
from webharvest_cli.core.fetcher import Fetcher, FetchConfig
from webharvest_cli.core.extractor import DataExtractor
from webharvest_cli.core.schema import ExtractionSchema, SchemaField, FieldType
from webharvest_cli.export.json_exporter import JsonExporter

# 1. 抓取网页
fetcher = Fetcher(FetchConfig(timeout=30))
result = fetcher.fetch("https://example.com")

# 2. 定义提取规则
schema = ExtractionSchema(
    name="demo",
    root_selector="article",
    fields=[
        SchemaField(name="title", selector="h1", field_type=FieldType.TEXT),
        SchemaField(name="content", selector=".body", field_type=FieldType.TEXT),
    ],
)

# 3. 提取数据
extractor = DataExtractor(fuzzy=True)
extraction = extractor.extract(result.content, schema)

# 4. 导出结果
exporter = JsonExporter()
exporter.export(extraction.data, "output.json")
```

### 兼容环境

| 环境 | 支持情况 |
|------|---------|
| Python 3.9 | ✅ |
| Python 3.10 | ✅ |
| Python 3.11 | ✅ |
| Python 3.12 | ✅ |
| Python 3.13 | ✅ |
| Windows | ✅ |
| macOS | ✅ |
| Linux | ✅ |

---

## 🤝 贡献指南

我们欢迎所有形式的贡献！请查看 [CONTRIBUTING.md](CONTRIBUTING.md) 了解详情。

### 快速贡献流程

1. Fork 本仓库
2. 创建特性分支：`git checkout -b feature/your-feature`
3. 提交代码：`git commit -m 'feat: add your feature'`
4. 推送分支：`git push origin feature/your-feature`
5. 提交 Pull Request

### 提交规范

- `feat:` 新增功能
- `fix:` 修复问题
- `docs:` 文档更新
- `refactor:` 代码重构
- `test:` 测试相关
- `chore:` 构建/工具变更

---

## 📄 开源协议

本项目基于 [MIT License](LICENSE) 开源。

---

<a id="繁體中文"></a>

## 🎉 專案介紹

**WebHarvest-CLI** 是一款輕量級的智慧網頁結構化資料採集命令列工具。其核心亮點在於**內建CSS選擇器模糊匹配引擎**——當目標網站改版導致原有選擇器失效時，工具能自動透過多種策略（屬性模糊匹配、文字內容匹配、DOM結構位置匹配）找到最可能的替代元素，實現**零配置容錯**。

### 💡 靈感來源

在網頁資料採集領域，最大的痛點不是「如何抓取」，而是「如何讓抓取器在網站改版後繼續工作」。傳統爬蟲在目標網站更新HTML結構後立即崩潰，維護成本極高。WebHarvest-CLI 正是為了解決這一問題而誕生——讓資料採集規則具備「自適應生存能力」。

### 🌟 自研差異化亮點

| 特性 | WebHarvest-CLI | 傳統爬蟲工具 |
|------|---------------|-------------|
| 選擇器容錯 | ✅ 四策略自動回退 | ❌ 選擇器失效即崩潰 |
| 依賴數量 | 6個核心依賴 | 通常10+ |
| 安裝方式 | pip一行命令 | 複雜環境配置 |
| 輸出格式 | JSON/CSV/Markdown/SQLite | 通常僅JSON |
| Schema定義 | 宣告式JSON | 程式設計式代碼 |

---

## ✨ 核心特性

- 🧠 **智慧選擇器引擎** — CSS選擇器失效時自動透過屬性/文字/結構三策略模糊匹配
- 📊 **宣告式Schema** — 用JSON定義提取規則，零代碼配置資料提取流程
- 📦 **多格式匯出** — 一鍵匯出為 JSON / CSV / Markdown / SQLite
- 🔄 **自動重試** — 內建指數退避重試機制，應對網路波動
- 🛡️ **反偵測** — 隨機User-Agent輪換、請求延遲控制
- 📋 **內建模板** — 文章/產品/連結提取模板開箱即用
- 🔍 **健康度檢測** — 批量檢查選擇器在目標頁面的存活狀態
- 📦 **批量採集** — 支援多URL並行抓取與資料提取
- ⚡ **零依賴核心** — 核心引擎僅依賴 httpx + beautifulsoup4
- 🧪 **完整測試** — 29個單元測試全覆蓋

---

## 🚀 快速開始

### 環境需求

- **Python** >= 3.9
- **pip** 最新版本

### 安裝

```bash
# 從PyPI安裝（推薦）
pip install webharvest-cli

# 或從原始碼安裝
git clone https://github.com/gitstq/WebHarvest-CLI.git
cd WebHarvest-CLI
pip install -e .
```

### 基本使用

```bash
# 抓取網頁並查看內容
webharvest fetch https://example.com

# 使用CSS選擇器提取特定元素
webharvest fetch https://example.com --selector "h1" --attr "text"

# 使用內建模板提取文章
webharvest extract https://news.example.com/article -t article -o article.json

# 使用內建模板提取產品資訊
webharvest extract https://shop.example.com/product -t product -f csv

# 使用自訂Schema提取
webharvest extract https://example.com -s my_schema.json -o result.json

# 檢查選擇器健康度
webharvest check https://example.com "h1.title" ".author" ".content"

# 批量抓取
webharvest batch https://a.com https://b.com https://c.com -s "h1" -o batch.json

# 查看內建模板
webharvest templates
```

---

## 📖 詳細使用指南

### 1. fetch 指令 — 網頁抓取

```bash
# 基本抓取
webharvest fetch https://example.com -o output.json

# 提取特定元素的文字
webharvest fetch https://example.com -s "h1.title"

# 提取特定元素的屬性
webharvest fetch https://example.com -s "img.logo" --attr "src"

# 使用代理
webharvest fetch https://example.com --proxy http://127.0.0.1:7890

# 查看原始HTML
webharvest fetch https://example.com --raw
```

### 2. extract 指令 — 結構化資料提取

```bash
# 使用內建文章模板
webharvest extract https://news.site.com/article-123 -t article

# 使用內建產品模板，匯出CSV
webharvest extract https://shop.site.com/product-456 -t product -f csv -o products.csv

# 使用自訂Schema
webharvest extract https://example.com -s ./my_schema.json -f markdown -o report.md
```

### 3. 自訂Schema編寫

建立一個JSON檔案定義提取規則：

```json
{
  "name": "my_extractor",
  "description": "自訂提取規則",
  "version": "1.0",
  "root_selector": ".data-container",
  "fields": [
    {"name": "title", "selector": "h2.title", "type": "text"},
    {"name": "price", "selector": ".price", "type": "regex", "regex": "([\\d,]+\\.?\\d*)", "group": 1},
    {"name": "image", "selector": ".product-img", "type": "attr", "attr": "src"},
    {"name": "tags", "selector": ".tag-item", "type": "text", "multiple": true}
  ]
}
```

**支援的欄位類型：**

| 類型 | 說明 | 範例 |
|------|------|------|
| `text` | 提取文字內容 | `{"type": "text"}` |
| `html` | 提取內部HTML | `{"type": "html"}` |
| `attr` | 提取元素屬性 | `{"type": "attr", "attr": "href"}` |
| `regex` | 正則表達式提取 | `{"type": "regex", "regex": "(\\d+)", "group": 1}` |
| `list` | 列表資料提取 | `{"type": "list", "item_selector": "li", "children": [...]}` |
| `nested` | 巢狀資料提取 | `{"type": "nested", "children": [...]}` |

---

## 💡 設計思路與迭代規劃

### 設計理念

1. **容錯優先** — 網頁結構變化是常態，選擇器失效不應導致整個採集流程崩潰
2. **宣告式配置** — 用JSON Schema定義提取規則，而非硬編碼，降低維護成本
3. **零依賴核心** — 核心引擎僅依賴 httpx 和 beautifulsoup4
4. **多格式輸出** — 一次採集，多種格式匯出

### 後續迭代計畫

- [ ] **v1.1** — 新增 JavaScript 渲染支援
- [ ] **v1.2** — 新增配置檔案熱重載
- [ ] **v1.3** — 新增增量採集和去重功能
- [ ] **v2.0** — 新增Web UI管理介面
- [ ] 歡迎社群PR貢獻！

---

## 📦 打包與部署指南

### 作為庫使用

```python
from webharvest_cli.core.fetcher import Fetcher, FetchConfig
from webharvest_cli.core.extractor import DataExtractor
from webharvest_cli.core.schema import ExtractionSchema, SchemaField, FieldType
from webharvest_cli.export.json_exporter import JsonExporter

# 1. 抓取網頁
fetcher = Fetcher(FetchConfig(timeout=30))
result = fetcher.fetch("https://example.com")

# 2. 定義提取規則
schema = ExtractionSchema(
    name="demo",
    root_selector="article",
    fields=[
        SchemaField(name="title", selector="h1", field_type=FieldType.TEXT),
        SchemaField(name="content", selector=".body", field_type=FieldType.TEXT),
    ],
)

# 3. 提取資料
extractor = DataExtractor(fuzzy=True)
extraction = extractor.extract(result.content, schema)

# 4. 匯出結果
exporter = JsonExporter()
exporter.export(extraction.data, "output.json")
```

### 相容環境

| 環境 | 支援情況 |
|------|---------|
| Python 3.9+ | ✅ |
| Windows / macOS / Linux | ✅ |

---

## 🤝 貢獻指南

歡迎所有形式的貢獻！請查看 [CONTRIBUTING.md](CONTRIBUTING.md)。

## 📄 開源協議

本專案基於 [MIT License](LICENSE) 開源。

---

<a id="english"></a>

## 🎉 Introduction

**WebHarvest-CLI** is a lightweight intelligent web structured data harvesting command-line tool. Its core innovation is a **built-in fuzzy CSS selector matching engine** — when a target website redesigns and breaks your original selectors, the tool automatically finds the most likely replacement elements through multiple strategies (attribute fuzzy matching, text content matching, DOM structure position matching), achieving **zero-configuration fault tolerance**.

### 💡 Inspiration

The biggest pain point in web data extraction isn't "how to scrape" — it's "how to keep scrapers working after website redesigns." Traditional crawlers break immediately when target sites update their HTML structure, leading to enormous maintenance costs. WebHarvest-CLI was born to solve this problem — giving data extraction rules **adaptive survival capability**.

### 🌟 Differentiation

| Feature | WebHarvest-CLI | Traditional Tools |
|---------|---------------|-------------------|
| Selector Fault Tolerance | ✅ 4-strategy auto-fallback | ❌ Breaks on selector failure |
| Dependencies | 6 core deps | Usually 10+ |
| Installation | One pip command | Complex setup |
| Output Formats | JSON/CSV/Markdown/SQLite | Usually JSON only |
| Schema Definition | Declarative JSON | Programmatic code |

---

## ✨ Core Features

- 🧠 **Smart Selector Engine** — Auto-fallback through attribute/text/structure strategies when CSS selectors fail
- 📊 **Declarative Schema** — Define extraction rules in JSON, zero-code configuration
- 📦 **Multi-format Export** — One-click export to JSON / CSV / Markdown / SQLite
- 🔄 **Auto Retry** — Built-in exponential backoff retry mechanism
- 🛡️ **Anti-Detection** — Random User-Agent rotation, request delay control
- 📋 **Built-in Templates** — Article/Product/Links extraction templates ready to use
- 🔍 **Health Check** — Batch verify selector survival status on target pages
- 📦 **Batch Harvesting** — Multi-URL parallel fetching and extraction
- ⚡ **Minimal Dependencies** — Core engine only requires httpx + beautifulsoup4
- 🧪 **Full Test Coverage** — 29 unit tests

---

## 🚀 Quick Start

### Requirements

- **Python** >= 3.9
- **pip** (latest)

### Installation

```bash
# Install from PyPI (recommended)
pip install webharvest-cli

# Or install from source
git clone https://github.com/gitstq/WebHarvest-CLI.git
cd WebHarvest-CLI
pip install -e .
```

### Basic Usage

```bash
# Fetch a webpage
webharvest fetch https://example.com

# Extract specific element with CSS selector
webharvest fetch https://example.com --selector "h1" --attr "text"

# Extract article using built-in template
webharvest extract https://news.example.com/article -t article -o article.json

# Extract product info using built-in template
webharvest extract https://shop.example.com/product -t product -f csv

# Extract with custom schema
webharvest extract https://example.com -s my_schema.json -o result.json

# Check selector health
webharvest check https://example.com "h1.title" ".author" ".content"

# Batch harvesting
webharvest batch https://a.com https://b.com https://c.com -s "h1" -o batch.json

# List built-in templates
webharvest templates
```

---

## 📖 Detailed Usage Guide

### 1. fetch — Web Page Fetching

```bash
# Basic fetch
webharvest fetch https://example.com -o output.json

# Extract element text
webharvest fetch https://example.com -s "h1.title"

# Extract element attribute
webharvest fetch https://example.com -s "img.logo" --attr "src"

# Use proxy
webharvest fetch https://example.com --proxy http://127.0.0.1:7890

# View raw HTML
webharvest fetch https://example.com --raw
```

### 2. extract — Structured Data Extraction

```bash
# Using built-in article template
webharvest extract https://news.site.com/article-123 -t article

# Using built-in product template, export as CSV
webharvest extract https://shop.site.com/product-456 -t product -f csv -o products.csv

# Using custom schema
webharvest extract https://example.com -s ./my_schema.json -f markdown -o report.md
```

### 3. Custom Schema

Create a JSON file to define extraction rules:

```json
{
  "name": "my_extractor",
  "description": "Custom extraction rules",
  "version": "1.0",
  "root_selector": ".data-container",
  "fields": [
    {"name": "title", "selector": "h2.title", "type": "text"},
    {"name": "price", "selector": ".price", "type": "regex", "regex": "([\\d,]+\\.?\\d*)", "group": 1},
    {"name": "image", "selector": ".product-img", "type": "attr", "attr": "src"},
    {"name": "tags", "selector": ".tag-item", "type": "text", "multiple": true}
  ]
}
```

**Supported Field Types:**

| Type | Description | Example |
|------|-------------|---------|
| `text` | Extract text content | `{"type": "text"}` |
| `html` | Extract inner HTML | `{"type": "html"}` |
| `attr` | Extract element attribute | `{"type": "attr", "attr": "href"}` |
| `regex` | Regex extraction | `{"type": "regex", "regex": "(\\d+)", "group": 1}` |
| `list` | List data extraction | `{"type": "list", "item_selector": "li", "children": [...]}` |
| `nested` | Nested data extraction | `{"type": "nested", "children": [...]}` |

### 4. check — Selector Health Check

```bash
# Check multiple selectors on a target page
webharvest check https://example.com "h1" ".author" ".content" ".tags a"
```

### 5. batch — Batch Harvesting

```bash
# Batch fetch multiple URLs
webharvest batch https://site1.com https://site2.com https://site3.com \
  -s "h1" \
  -f csv \
  -o batch_results.csv \
  --delay 2.0
```

---

## 💡 Design Philosophy & Roadmap

### Design Principles

1. **Fault Tolerance First** — Website structure changes are normal; selector failures shouldn't crash the entire pipeline
2. **Declarative Configuration** — Define extraction rules with JSON Schema, not hardcoded logic
3. **Minimal Dependencies** — Core engine only requires httpx and beautifulsoup4
4. **Multi-format Output** — One extraction, multiple export formats

### Technology Choices

| Technology | Reason |
|-----------|--------|
| **httpx** | Modern async HTTP client, great API, HTTP/2 support |
| **BeautifulSoup4** | De facto standard for HTML parsing, fault-tolerant |
| **lxml** | High-performance HTML/XML parsing backend |
| **Click** | Most mature Python CLI framework |
| **Rich** | Beautiful terminal output with tables, progress bars, panels |
| **Pydantic** | Data validation and serialization, type-safe |

### Roadmap

- [ ] **v1.1** — JavaScript rendering support (optional Playwright integration)
- [ ] **v1.2** — Hot-reload configuration and runtime schema switching
- [ ] **v1.3** — Incremental harvesting and deduplication
- [ ] **v2.0** — Web UI management interface
- [ ] **v2.1** — Distributed harvesting scheduling
- [ ] Community PRs welcome!

---

## 📦 Packaging & Deployment

### Use as a Library

```python
from webharvest_cli.core.fetcher import Fetcher, FetchConfig
from webharvest_cli.core.extractor import DataExtractor
from webharvest_cli.core.schema import ExtractionSchema, SchemaField, FieldType
from webharvest_cli.export.json_exporter import JsonExporter

# 1. Fetch webpage
fetcher = Fetcher(FetchConfig(timeout=30))
result = fetcher.fetch("https://example.com")

# 2. Define extraction rules
schema = ExtractionSchema(
    name="demo",
    root_selector="article",
    fields=[
        SchemaField(name="title", selector="h1", field_type=FieldType.TEXT),
        SchemaField(name="content", selector=".body", field_type=FieldType.TEXT),
    ],
)

# 3. Extract data
extractor = DataExtractor(fuzzy=True)
extraction = extractor.extract(result.content, schema)

# 4. Export results
exporter = JsonExporter()
exporter.export(extraction.data, "output.json")
```

### Compatible Environments

| Environment | Support |
|-------------|---------|
| Python 3.9+ | ✅ |
| Windows / macOS / Linux | ✅ |

---

## 🤝 Contributing

Contributions of all forms are welcome! See [CONTRIBUTING.md](CONTRIBUTING.md) for details.

### Quick Contribution Flow

1. Fork this repository
2. Create a feature branch: `git checkout -b feature/your-feature`
3. Commit your code: `git commit -m 'feat: add your feature'`
4. Push the branch: `git push origin feature/your-feature`
5. Submit a Pull Request

### Commit Convention

- `feat:` New feature
- `fix:` Bug fix
- `docs:` Documentation update
- `refactor:` Code refactoring
- `test:` Test related
- `chore:` Build/tooling changes

---

## 📄 License

This project is licensed under the [MIT License](LICENSE).

---

<p align="center">
  Made with ❤️ by <a href="https://github.com/gitstq">gitstq</a>
</p>
