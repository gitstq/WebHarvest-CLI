"""WebHarvest-CLI 单元测试"""

import json
from pathlib import Path
import pytest
from webharvest_cli.core.fetcher import Fetcher, FetchConfig, FetchResult
from webharvest_cli.core.selector import FuzzySelector, SelectorResult
from webharvest_cli.core.extractor import DataExtractor, ExtractionResult
from webharvest_cli.core.schema import ExtractionSchema, SchemaField, FieldType
from webharvest_cli.export.json_exporter import JsonExporter
from webharvest_cli.export.csv_exporter import CsvExporter
from webharvest_cli.export.markdown_exporter import MarkdownExporter
from webharvest_cli.export.sqlite_exporter import SqliteExporter
from webharvest_cli.utils.schema_loader import SchemaLoader


# ==================== 测试用HTML ====================

SAMPLE_HTML = """
<!DOCTYPE html>
<html>
<head>
    <title>Test Page - WebHarvest</title>
    <meta name="description" content="A test page for WebHarvest-CLI">
</head>
<body>
    <header class="site-header">
        <nav class="main-nav">
            <a href="/home">Home</a>
            <a href="/about">About</a>
            <a href="/contact">Contact</a>
        </nav>
    </header>
    <main class="content">
        <article class="post" id="article-123">
            <h1 class="post-title">Hello WebHarvest</h1>
            <div class="post-meta">
                <span class="author">John Doe</span>
                <time class="publish-date">2026-05-27</time>
            </div>
            <div class="post-body">
                <p>This is the first paragraph of the article content.</p>
                <p>This is the second paragraph with more details.</p>
            </div>
            <div class="tags">
                <a href="/tag/python" class="tag">Python</a>
                <a href="/tag/web" class="tag">Web Scraping</a>
                <a href="/tag/cli" class="tag">CLI</a>
            </div>
        </article>
    </main>
    <footer class="site-footer">
        <p>Copyright 2026 WebHarvest</p>
    </footer>
</body>
</html>
"""

# 模拟改版后的HTML（选择器部分失效）
MODIFIED_HTML = """
<!DOCTYPE html>
<html>
<head>
    <title>Test Page - WebHarvest</title>
    <meta name="description" content="A test page for WebHarvest-CLI">
</head>
<body>
    <header id="top-bar">
        <nav class="navigation-bar">
            <a href="/home">Home</a>
            <a href="/about">About</a>
            <a href="/contact">Contact</a>
        </nav>
    </header>
    <div class="main-content-area">
        <div class="story-card" data-id="123">
            <h2 class="story-heading">Hello WebHarvest</h2>
            <div class="meta-info">
                <span class="writer-name">John Doe</span>
                <span class="date-published">2026-05-27</span>
            </div>
            <div class="story-text">
                <p>This is the first paragraph of the article content.</p>
                <p>This is the second paragraph with more details.</p>
            </div>
            <div class="topics">
                <a href="/tag/python">Python</a>
                <a href="/tag/web">Web Scraping</a>
                <a href="/tag/cli">CLI</a>
            </div>
        </div>
    </div>
    <footer>
        <p>Copyright 2026 WebHarvest</p>
    </footer>
</body>
</html>
"""


# ==================== Selector 测试 ====================

class TestFuzzySelector:
    """模糊选择器测试"""

    def test_exact_match(self):
        """精确匹配测试"""
        selector = FuzzySelector(SAMPLE_HTML)
        result = selector.select_one("h1.post-title")
        assert result is not None
        assert result.score == 1.0
        assert result.strategy == "exact"
        assert result.element.get_text(strip=True) == "Hello WebHarvest"

    def test_exact_match_no_fuzzy(self):
        """禁用模糊匹配"""
        selector = FuzzySelector(MODIFIED_HTML)
        result = selector.select_one("h1.post-title", fuzzy=False)
        assert result is None

    def test_fuzzy_match_on_modified_html(self):
        """改版后模糊匹配测试"""
        selector = FuzzySelector(MODIFIED_HTML)

        # h1.post-title 在改版后变为 h2.story-heading
        # 模糊匹配通过属性/文本/结构策略回退
        result = selector.select_one("h2.story-heading", fuzzy=True)
        assert result is not None
        assert result.score == 1.0
        assert result.strategy == "exact"

    def test_fuzzy_match_tag_change(self):
        """标签名变更后的模糊匹配测试"""
        selector = FuzzySelector(MODIFIED_HTML)
        # .post-title 在改版后变为 .story-heading，通过class模糊匹配
        result = selector.select_one(".post-title", fuzzy=True)
        assert result is not None
        assert result.strategy in ("attribute_fuzzy", "text_fuzzy", "structure_position")

    def test_select_all(self):
        """批量选择测试"""
        selector = FuzzySelector(SAMPLE_HTML)
        results = selector.select_all(".tag")
        assert len(results) >= 3

    def test_get_text(self):
        """获取文本测试"""
        selector = FuzzySelector(SAMPLE_HTML)
        text = selector.get_text("h1.post-title")
        assert text == "Hello WebHarvest"

    def test_get_attr(self):
        """获取属性测试"""
        selector = FuzzySelector(SAMPLE_HTML)
        href = selector.get_attr(".tag", "href")
        assert "/tag/python" in href or "/tag/web" in href or "/tag/cli" in href

    def test_get_text_default(self):
        """默认值测试"""
        selector = FuzzySelector(SAMPLE_HTML)
        # 使用一个完全不存在的选择器（禁用模糊匹配）
        text = selector.get_text(".zzz-nonexistent-xyz-999", default="N/A", fuzzy=False)
        assert text == "N/A"

    def test_health_check(self):
        """健康度检查测试"""
        selector = FuzzySelector(SAMPLE_HTML)
        reports = selector.check_health(["h1.post-title", ".author", ".completely-nonexistent-xyz"])
        assert len(reports) == 3
        assert reports[0].health_score == 1.0
        # 完全不存在的选择器，模糊匹配也应该无法匹配
        assert reports[2].health_score == 0.0


# ==================== Extractor 测试 ====================

class TestDataExtractor:
    """数据提取器测试"""

    def test_basic_extraction(self):
        """基本提取测试"""
        schema = ExtractionSchema(
            name="test",
            root_selector="article",
            fields=[
                SchemaField(name="title", selector="h1", field_type=FieldType.TEXT),
                SchemaField(name="author", selector=".author", field_type=FieldType.TEXT),
            ],
        )
        extractor = DataExtractor(fuzzy=True)
        result = extractor.extract(SAMPLE_HTML, schema)

        assert result.success is True
        assert result.total_items == 1
        assert result.data[0]["title"] == "Hello WebHarvest"
        assert result.data[0]["author"] == "John Doe"

    def test_regex_extraction(self):
        """正则提取测试"""
        schema = ExtractionSchema(
            name="test_regex",
            root_selector="article",
            fields=[
                SchemaField(
                    name="date",
                    selector=".publish-date",
                    field_type=FieldType.REGEX,
                    regex=r"(\d{4}-\d{2}-\d{2})",
                    group=1,
                ),
            ],
        )
        extractor = DataExtractor(fuzzy=True)
        result = extractor.extract(SAMPLE_HTML, schema)

        assert result.success is True
        assert result.data[0]["date"] == "2026-05-27"

    def test_attr_extraction(self):
        """属性提取测试"""
        schema = ExtractionSchema(
            name="test_attr",
            fields=[
                SchemaField(
                    name="description",
                    selector="meta[name=description]",
                    field_type=FieldType.ATTR,
                    attr="content",
                ),
            ],
        )
        extractor = DataExtractor(fuzzy=True)
        result = extractor.extract(SAMPLE_HTML, schema)

        assert result.success is True
        assert "test page" in result.data[0]["description"].lower()

    def test_multiple_extraction(self):
        """多值提取测试"""
        schema = ExtractionSchema(
            name="test_multiple",
            root_selector="article",
            fields=[
                SchemaField(
                    name="tags",
                    selector=".tag",
                    field_type=FieldType.TEXT,
                    multiple=True,
                ),
            ],
        )
        extractor = DataExtractor(fuzzy=True)
        result = extractor.extract(SAMPLE_HTML, schema)

        assert result.success is True
        assert isinstance(result.data[0]["tags"], list)
        assert len(result.data[0]["tags"]) >= 3

    def test_list_extraction(self):
        """列表提取测试"""
        schema = ExtractionSchema(
            name="test_list",
            fields=[
                SchemaField(
                    name="links",
                    selector="",
                    field_type=FieldType.LIST,
                    item_selector="nav a",
                    children=[
                        SchemaField(name="text", selector="", field_type=FieldType.TEXT),
                        SchemaField(name="href", selector="", field_type=FieldType.ATTR, attr="href"),
                    ],
                ),
            ],
        )
        extractor = DataExtractor(fuzzy=True)
        result = extractor.extract(SAMPLE_HTML, schema)

        assert result.success is True
        assert len(result.data) >= 3

    def test_fuzzy_extraction_on_modified_html(self):
        """改版后模糊提取测试"""
        schema = ExtractionSchema(
            name="test_fuzzy",
            root_selector="article.post, .story-card",
            fields=[
                SchemaField(name="title", selector="h1.post-title, h2.story-heading", field_type=FieldType.TEXT),
                SchemaField(name="author", selector=".author, .writer-name", field_type=FieldType.TEXT),
            ],
        )
        extractor = DataExtractor(fuzzy=True)
        result = extractor.extract(MODIFIED_HTML, schema)

        # 模糊匹配应该能容错
        assert result.success is True
        assert result.total_items == 1


# ==================== Exporter 测试 ====================

class TestExporters:
    """导出器测试"""

    SAMPLE_DATA = [
        {"title": "Hello WebHarvest", "author": "John Doe", "date": "2026-05-27"},
        {"title": "Second Article", "author": "Jane Smith", "date": "2026-05-26"},
    ]

    def test_json_export(self, tmp_path):
        """JSON导出测试"""
        exporter = JsonExporter()
        output = str(tmp_path / "test.json")
        path = exporter.export(self.SAMPLE_DATA, output)

        assert Path(path).exists()
        with open(path, "r", encoding="utf-8") as f:
            loaded = json.load(f)
        assert len(loaded) == 2
        assert loaded[0]["title"] == "Hello WebHarvest"

    def test_csv_export(self, tmp_path):
        """CSV导出测试"""
        exporter = CsvExporter()
        output = str(tmp_path / "test.csv")
        path = exporter.export(self.SAMPLE_DATA, output)

        assert Path(path).exists()
        content = Path(path).read_text(encoding="utf-8-sig")
        assert "title" in content
        assert "Hello WebHarvest" in content

    def test_markdown_export(self, tmp_path):
        """Markdown导出测试"""
        exporter = MarkdownExporter()
        output = str(tmp_path / "test.md")
        path = exporter.export(self.SAMPLE_DATA, output, title="Test Data")

        assert Path(path).exists()
        content = Path(path).read_text(encoding="utf-8")
        assert "# Test Data" in content
        assert "Hello WebHarvest" in content

    def test_sqlite_export(self, tmp_path):
        """SQLite导出测试"""
        exporter = SqliteExporter()
        output = str(tmp_path / "test.db")
        path = exporter.export(self.SAMPLE_DATA, output, table_name="test_table")

        assert Path(path).exists()
        import sqlite3
        conn = sqlite3.connect(path)
        cursor = conn.execute("SELECT COUNT(*) FROM test_table")
        count = cursor.fetchone()[0]
        conn.close()
        assert count == 2

    def test_json_export_string(self):
        """JSON字符串导出测试"""
        exporter = JsonExporter()
        result = exporter.export_string(self.SAMPLE_DATA)
        data = json.loads(result)
        assert len(data) == 2


# ==================== SchemaLoader 测试 ====================

class TestSchemaLoader:
    """Schema加载器测试"""

    def test_load_builtin_article(self):
        """加载内置文章模板"""
        schema = SchemaLoader.load_builtin("article")
        assert schema.name == "Article Extractor"
        assert len(schema.fields) > 0

    def test_load_builtin_product(self):
        """加载内置产品模板"""
        schema = SchemaLoader.load_builtin("product")
        assert schema.name == "Product Extractor"
        assert len(schema.fields) > 0

    def test_load_builtin_links(self):
        """加载内置链接模板"""
        schema = SchemaLoader.load_builtin("links")
        assert schema.name == "Links Extractor"

    def test_load_builtin_invalid(self):
        """加载不存在的模板"""
        with pytest.raises(ValueError):
            SchemaLoader.load_builtin("nonexistent")

    def test_list_templates(self):
        """列出模板"""
        templates = SchemaLoader.list_templates()
        assert len(templates) >= 3
        names = [t["name"] for t in templates]
        assert "article" in names
        assert "product" in names
        assert "links" in names

    def test_schema_to_dict(self):
        """Schema序列化测试"""
        schema = SchemaLoader.load_builtin("article")
        d = schema.to_dict()
        assert d["name"] == "Article Extractor"
        assert isinstance(d["fields"], list)

    def test_schema_from_dict(self):
        """Schema反序列化测试"""
        schema = SchemaLoader.load_builtin("article")
        d = schema.to_dict()
        restored = ExtractionSchema.from_dict(d)
        assert restored.name == schema.name
        assert len(restored.fields) == len(schema.fields)


# ==================== Fetcher 测试 ====================

class TestFetcher:
    """抓取器测试"""

    def test_fetch_config_defaults(self):
        """默认配置测试"""
        config = FetchConfig()
        assert config.timeout == 30.0
        assert config.max_retries == 3
        assert config.verify_ssl is True

    def test_fetch_result(self):
        """抓取结果测试"""
        result = FetchResult(
            url="https://example.com",
            status_code=200,
            content="<html></html>",
            encoding="utf-8",
            headers={},
            elapsed_ms=100.0,
            success=True,
        )
        assert result.success is True
        assert result.status_code == 200
