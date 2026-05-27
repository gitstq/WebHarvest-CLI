"""
WebHarvest-CLI — 轻量级智能网页结构化数据采集引擎

命令行入口
"""

import sys
import json
import logging
from pathlib import Path
from typing import Optional

import click
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.progress import Progress, SpinnerColumn, TextColumn
from rich import print as rprint

from webharvest_cli import __version__
from webharvest_cli.core.fetcher import Fetcher, FetchConfig
from webharvest_cli.core.selector import FuzzySelector
from webharvest_cli.core.extractor import DataExtractor
from webharvest_cli.core.schema import ExtractionSchema, SchemaField, FieldType
from webharvest_cli.export.json_exporter import JsonExporter
from webharvest_cli.export.csv_exporter import CsvExporter
from webharvest_cli.export.markdown_exporter import MarkdownExporter
from webharvest_cli.export.sqlite_exporter import SqliteExporter
from webharvest_cli.utils.logger import setup_logger
from webharvest_cli.utils.config import load_config, save_config, get_default_config
from webharvest_cli.utils.schema_loader import SchemaLoader

console = Console()


def _version_msg():
    return f"WebHarvest-CLI v{__version__}"


@click.group()
@click.version_option(version=__version__, prog_name="webharvest")
@click.option("-v", "--verbose", is_flag=True, help="启用详细日志输出")
@click.option("-q", "--quiet", is_flag=True, help="静默模式，仅输出错误")
@click.option("--config", "config_path", default=None, help="自定义配置文件路径")
@click.pass_context
def cli(ctx, verbose, quiet, config_path):
    """
    🌾 WebHarvest-CLI — 轻量级智能网页结构化数据采集引擎

    内置CSS选择器模糊匹配算法，网站改版后自动容错。
    支持多种输出格式：JSON / CSV / Markdown / SQLite。
    """
    ctx.ensure_object(dict)

    if quiet:
        log_level = "ERROR"
    elif verbose:
        log_level = "DEBUG"
    else:
        log_level = "INFO"

    logger = setup_logger(level=log_level)
    ctx.obj["logger"] = logger
    ctx.obj["config"] = load_config(config_path)


@cli.command()
@click.argument("url")
@click.option("-o", "--output", default=None, help="输出文件路径")
@click.option("-f", "--format", "output_format", type=click.Choice(["json", "csv", "markdown", "sqlite"]),
              default="json", help="输出格式")
@click.option("-s", "--selector", default=None, help="CSS选择器（提取特定元素）")
@click.option("--attr", default=None, help="提取元素属性（需配合--selector使用）")
@click.option("--proxy", default=None, help="HTTP代理地址")
@click.option("--timeout", default=30, type=float, help="请求超时时间（秒）")
@click.option("--no-fuzzy", is_flag=True, help="禁用模糊匹配")
@click.option("--raw", is_flag=True, help="输出原始HTML内容")
@click.pass_context
def fetch(ctx, url, output, output_format, selector, attr, proxy, timeout, no_fuzzy, raw):
    """
    🌐 抓取网页内容并提取数据

    URL: 目标网页地址
    """
    config = ctx.obj["config"]

    # 配置抓取器
    fetch_config = FetchConfig(
        timeout=timeout,
        proxy=proxy or config["fetch"].get("proxy", ""),
        verify_ssl=config["fetch"].get("verify_ssl", True),
    )

    fetcher = Fetcher(fetch_config)

    with console.status("[bold green]正在抓取网页...", spinner="dots"):
        result = fetcher.fetch(url)

    if not result.success:
        console.print(f"[red]❌ 抓取失败: {result.error}[/red]")
        sys.exit(1)

    console.print(f"[green]✅ 抓取成功[/green] | 状态码: {result.status_code} | 耗时: {result.elapsed_ms}ms")

    if raw:
        console.print(Panel(result.content[:2000], title="原始HTML", border_style="blue"))
        return

    # 使用选择器提取
    if selector:
        fuzzy_selector = FuzzySelector(result.content)
        if attr:
            value = fuzzy_selector.get_attr(selector, attr, fuzzy=not no_fuzzy)
            console.print(f"[cyan]属性值:[/cyan] {value}")
        else:
            sel_result = fuzzy_selector.select_one(selector, fuzzy=not no_fuzzy)
            if sel_result:
                text = sel_result.element.get_text(strip=True) if sel_result.element else "N/A"
                strategy_info = f" (策略: {sel_result.strategy}, 置信度: {sel_result.score})"
                console.print(f"[cyan]提取结果{strategy_info}:[/cyan]")
                console.print(text)
            else:
                console.print("[yellow]⚠️ 未匹配到任何元素[/yellow]")
        return

    # 默认输出：保存为文件
    if not output:
        ext_map = {"json": ".json", "csv": ".csv", "markdown": ".md", "sqlite": ".db"}
        output = f"./output/harvest_{int(__import__('time').time())}{ext_map[output_format]}"

    # 使用默认Schema提取结构化数据
    extractor = DataExtractor(fuzzy=not no_fuzzy)
    schema = ExtractionSchema(
        name="auto_extract",
        root_selector="",
        fields=[
            SchemaField(name="title", selector="title", field_type=FieldType.TEXT),
            SchemaField(name="description", selector="meta[name=description]",
                       field_type=FieldType.ATTR, attr="content"),
            SchemaField(name="h1", selector="h1", field_type=FieldType.TEXT),
            SchemaField(name="links_count", selector="a[href]", field_type=FieldType.TEXT,
                       default="0"),
        ],
    )

    extraction = extractor.extract(result.content, schema)

    # 导出
    _export_data(extraction.data, output, output_format, config)


@cli.command()
@click.argument("url")
@click.option("-s", "--schema", "schema_path", default=None, help="自定义Schema文件路径")
@click.option("-t", "--template", type=click.Choice(["article", "product", "links"]),
              default=None, help="使用内置模板")
@click.option("-o", "--output", default=None, help="输出文件路径")
@click.option("-f", "--format", "output_format", type=click.Choice(["json", "csv", "markdown", "sqlite"]),
              default="json", help="输出格式")
@click.option("--proxy", default=None, help="HTTP代理地址")
@click.option("--timeout", default=30, type=float, help="请求超时时间（秒）")
@click.option("--no-fuzzy", is_flag=True, help="禁用模糊匹配")
@click.pass_context
def extract(ctx, url, schema_path, template, output, output_format, proxy, timeout, no_fuzzy):
    """
    📊 根据Schema提取结构化数据

    URL: 目标网页地址
    """
    config = ctx.obj["config"]

    # 加载Schema
    if schema_path:
        try:
            schema = SchemaLoader.load(schema_path)
        except FileNotFoundError as e:
            console.print(f"[red]❌ {e}[/red]")
            sys.exit(1)
    elif template:
        schema = SchemaLoader.load_builtin(template)
    else:
        console.print("[yellow]⚠️ 请指定 --schema 或 --template[/yellow]")
        console.print("可用模板: article, product, links")
        sys.exit(1)

    # 抓取
    fetch_config = FetchConfig(
        timeout=timeout,
        proxy=proxy or config["fetch"].get("proxy", ""),
    )
    fetcher = Fetcher(fetch_config)

    with console.status("[bold green]正在抓取网页...", spinner="dots"):
        result = fetcher.fetch(url)

    if not result.success:
        console.print(f"[red]❌ 抓取失败: {result.error}[/red]")
        sys.exit(1)

    console.print(f"[green]✅ 抓取成功[/green] | 状态码: {result.status_code} | 耗时: {result.elapsed_ms}ms")

    # 提取
    with console.status("[bold green]正在提取数据...", spinner="dots"):
        extractor = DataExtractor(fuzzy=not no_fuzzy)
        extraction = extractor.extract(result.content, schema)

    if not extraction.success:
        console.print(f"[red]❌ 提取失败: {'; '.join(extraction.errors)}[/red]")
        sys.exit(1)

    console.print(f"[green]✅ 提取成功[/green] | 共 {extraction.total_items} 条记录")

    if extraction.warnings:
        for w in extraction.warnings:
            console.print(f"[yellow]⚠️ {w}[/yellow]")

    # 显示统计
    stats = extraction.stats
    console.print(f"  📊 字段匹配: {stats.get('fields_matched', 0)}/{stats.get('fields_total', 0)}"
                  f" | 模糊匹配: {stats.get('fields_fuzzy', 0)}"
                  f" | 失败: {stats.get('fields_failed', 0)}")

    # 输出
    if not output:
        ext_map = {"json": ".json", "csv": ".csv", "markdown": ".md", "sqlite": ".db"}
        safe_name = schema.name.replace(" ", "_").lower()
        output = f"./output/{safe_name}_{int(__import__('time').time())}{ext_map[output_format]}"

    _export_data(extraction.data, output, output_format, config)

    # 显示数据预览
    if extraction.data:
        _preview_data(extraction.data)


@cli.command()
@click.argument("urls", nargs=-1, required=True)
@click.option("-s", "--selector", required=True, help="CSS选择器")
@click.option("-o", "--output", default=None, help="输出文件路径")
@click.option("-f", "--format", "output_format", type=click.Choice(["json", "csv"]),
              default="json", help="输出格式")
@click.option("--delay", default=1.0, type=float, help="请求间隔（秒）")
@click.option("--proxy", default=None, help="HTTP代理地址")
@click.pass_context
def batch(ctx, urls, selector, output, output_format, delay, proxy):
    """
    📦 批量抓取多个URL并提取数据

    URLS: 目标网页地址列表（空格分隔）
    """
    config = ctx.obj["config"]

    fetch_config = FetchConfig(
        delay_between_requests=delay,
        proxy=proxy or config["fetch"].get("proxy", ""),
    )
    fetcher = Fetcher(fetch_config)

    all_data = []
    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        console=console,
    ) as progress:
        task = progress.add_task(f"批量抓取中... (0/{len(urls)})", total=len(urls))

        for i, url in enumerate(urls, 1):
            progress.update(task, description=f"抓取中... ({i}/{len(urls)}) - {url[:50]}")
            result = fetcher.fetch(url)

            if result.success:
                fuzzy_sel = FuzzySelector(result.content)
                text = fuzzy_sel.get_text(selector)
                all_data.append({
                    "url": url,
                    "status": "success",
                    "extracted_text": text[:500],
                })
            else:
                all_data.append({
                    "url": url,
                    "status": "failed",
                    "error": result.error,
                })

            progress.advance(task)

    success_count = sum(1 for d in all_data if d["status"] == "success")
    console.print(f"\n[green]✅ 批量抓取完成[/green] | 成功: {success_count}/{len(urls)}")

    if not output:
        ext_map = {"json": ".json", "csv": ".csv"}
        output = f"./output/batch_{int(__import__('time').time())}{ext_map[output_format]}"

    _export_data(all_data, output, output_format, config)


@cli.command("templates")
def list_templates():
    """
    📋 列出所有内置提取模板
    """
    templates = SchemaLoader.list_templates()

    table = Table(title="📋 内置提取模板")
    table.add_column("模板名称", style="cyan", no_wrap=True)
    table.add_column("描述", style="white")

    for t in templates:
        table.add_row(t["name"], t["description"])

    console.print(table)


@cli.command("check")
@click.argument("url")
@click.argument("selectors", nargs=-1, required=True)
@click.option("--proxy", default=None, help="HTTP代理地址")
@click.pass_context
def check(ctx, url, selectors, proxy):
    """
    🔍 检查CSS选择器在目标页面的匹配健康度

    URL: 目标网页地址
    SELECTORS: CSS选择器列表（空格分隔）
    """
    config = ctx.obj["config"]
    fetch_config = FetchConfig(proxy=proxy or config["fetch"].get("proxy", ""))
    fetcher = Fetcher(fetch_config)

    with console.status("[bold green]正在抓取网页...", spinner="dots"):
        result = fetcher.fetch(url)

    if not result.success:
        console.print(f"[red]❌ 抓取失败: {result.error}[/red]")
        sys.exit(1)

    fuzzy_sel = FuzzySelector(result.content)
    health_reports = fuzzy_sel.check_health(list(selectors))

    table = Table(title=f"🔍 选择器健康度报告 — {url}")
    table.add_column("选择器", style="cyan", no_wrap=True)
    table.add_column("状态", no_wrap=True)
    table.add_column("置信度", no_wrap=True)
    table.add_column("详情", style="white")

    for report in health_reports:
        if report.health_score >= 0.9:
            status = "[green]✅ 健康[/green]"
        elif report.health_score >= 0.5:
            status = "[yellow]⚠️ 容错[/yellow]"
        else:
            status = "[red]❌ 失败[/red]"

        score_str = f"{report.health_score:.0%}"
        detail = report.details[0] if report.details else "N/A"

        table.add_row(report.selector, status, score_str, detail)

    console.print(table)


@cli.command()
def config_cmd():
    """
    ⚙️ 显示当前配置
    """
    cfg = load_config()
    console.print(Panel(
        json.dumps(cfg, indent=2, ensure_ascii=False),
        title="⚙️ 当前配置",
        border_style="blue",
    ))


def _export_data(data, output, output_format, config):
    """导出数据到文件"""
    exporters = {
        "json": JsonExporter(),
        "csv": CsvExporter(),
        "markdown": MarkdownExporter(),
        "sqlite": SqliteExporter(),
    }

    exporter = exporters[output_format]
    path = exporter.export(data, output)
    console.print(f"[green]💾 数据已保存至: {path}[/green]")


def _preview_data(data):
    """在终端预览数据"""
    if not data:
        return

    preview = data[:5]
    table = Table(title="📊 数据预览（前5条）")

    if isinstance(preview, list) and preview:
        # 获取所有字段名
        fieldnames = []
        for item in preview:
            if isinstance(item, dict):
                for key in item.keys():
                    if key not in fieldnames:
                        fieldnames.append(key)

        for name in fieldnames:
            table.add_column(name, style="cyan", max_width=40, no_wrap=False)

        for item in preview:
            if isinstance(item, dict):
                row = []
                for name in fieldnames:
                    value = str(item.get(name, ""))[:50]
                    row.append(value)
                table.add_row(*row)

    console.print(table)


def main():
    cli()


if __name__ == "__main__":
    main()
