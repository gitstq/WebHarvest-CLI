"""
智能HTTP页面抓取器

特性：
- 随机User-Agent轮换
- 自动重试与退避策略
- 请求延迟控制
- 代理支持
- 编码自动检测
"""

import random
import time
import logging
from typing import Optional, Dict, Any, List
from dataclasses import dataclass, field

import httpx

logger = logging.getLogger(__name__)

# 常用浏览器 User-Agent 池
_USER_AGENTS = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:126.0) Gecko/20100101 Firefox/126.0",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.5 Safari/605.1.15",
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36 Edg/125.0.0.0",
    "Mozilla/5.0 (X11; Linux x86_64; rv:126.0) Gecko/20100101 Firefox/126.0",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
]


@dataclass
class FetchConfig:
    """抓取配置"""
    timeout: float = 30.0
    max_retries: int = 3
    retry_delay: float = 1.0
    retry_backoff: float = 2.0
    delay_between_requests: float = 0.5
    follow_redirects: bool = True
    max_redirects: int = 5
    verify_ssl: bool = True
    proxy: Optional[str] = None
    headers: Dict[str, str] = field(default_factory=dict)
    cookies: Dict[str, str] = field(default_factory=dict)


@dataclass
class FetchResult:
    """抓取结果"""
    url: str
    status_code: int
    content: str
    encoding: str
    headers: Dict[str, str]
    elapsed_ms: float
    success: bool
    error: Optional[str] = None


class Fetcher:
    """
    智能HTTP页面抓取器

    支持自动重试、随机UA、请求延迟、代理等特性。
    """

    def __init__(self, config: Optional[FetchConfig] = None):
        self.config = config or FetchConfig()
        self._client: Optional[httpx.Client] = None
        self._last_request_time: float = 0.0

    def _get_headers(self) -> Dict[str, str]:
        """生成请求头，自动填充User-Agent"""
        headers = {
            "User-Agent": random.choice(_USER_AGENTS),
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8,en-US;q=0.7",
            "Accept-Encoding": "gzip, deflate, br",
            "Connection": "keep-alive",
            "Cache-Control": "no-cache",
        }
        headers.update(self.config.headers)
        return headers

    def _ensure_delay(self):
        """确保请求间有足够的延迟"""
        now = time.time()
        elapsed = now - self._last_request_time
        if elapsed < self.config.delay_between_requests:
            time.sleep(self.config.delay_between_requests - elapsed)
        self._last_request_time = time.time()

    def _create_client(self) -> httpx.Client:
        """创建HTTP客户端"""
        client_kwargs = {
            "timeout": httpx.Timeout(self.config.timeout),
            "follow_redirects": self.config.follow_redirects,
            "max_redirects": self.config.max_redirects,
            "verify": self.config.verify_ssl,
            "headers": self._get_headers(),
            "cookies": self.config.cookies,
        }
        if self.config.proxy:
            client_kwargs["proxy"] = self.config.proxy
        return httpx.Client(**client_kwargs)

    def fetch(self, url: str, method: str = "GET",
              params: Optional[Dict[str, Any]] = None,
              data: Optional[Dict[str, Any]] = None,
              json_data: Optional[Dict[str, Any]] = None) -> FetchResult:
        """
        抓取指定URL的页面内容

        Args:
            url: 目标URL
            method: HTTP方法 (GET/POST)
            params: URL查询参数
            data: 表单数据
            json_data: JSON数据

        Returns:
            FetchResult 抓取结果
        """
        self._ensure_delay()

        last_error = None
        for attempt in range(self.config.max_retries):
            try:
                with self._create_client() as client:
                    start_time = time.time()
                    response = client.request(
                        method=method.upper(),
                        url=url,
                        params=params,
                        data=data,
                        json=json_data,
                    )
                    elapsed_ms = (time.time() - start_time) * 1000

                    # 自动检测编码
                    response.encoding = response.charset_encoding or "utf-8"

                    return FetchResult(
                        url=str(response.url),
                        status_code=response.status_code,
                        content=response.text,
                        encoding=response.encoding,
                        headers=dict(response.headers),
                        elapsed_ms=round(elapsed_ms, 2),
                        success=True,
                    )

            except httpx.TimeoutException as e:
                last_error = f"请求超时: {e}"
                logger.warning(f"第{attempt + 1}次尝试超时: {url}")
            except httpx.ConnectError as e:
                last_error = f"连接错误: {e}"
                logger.warning(f"第{attempt + 1}次尝试连接失败: {url}")
            except httpx.HTTPStatusError as e:
                last_error = f"HTTP状态错误: {e.response.status_code}"
                logger.warning(f"第{attempt + 1}次尝试HTTP错误: {e.response.status_code}")
            except Exception as e:
                last_error = f"未知错误: {e}"
                logger.warning(f"第{attempt + 1}次尝试失败: {e}")

            # 退避重试
            if attempt < self.config.max_retries - 1:
                delay = self.config.retry_delay * (self.config.retry_backoff ** attempt)
                time.sleep(delay)

        return FetchResult(
            url=url,
            status_code=0,
            content="",
            encoding="utf-8",
            headers={},
            elapsed_ms=0,
            success=False,
            error=last_error,
        )

    def fetch_many(self, urls: List[str]) -> List[FetchResult]:
        """
        批量抓取多个URL

        Args:
            urls: URL列表

        Returns:
            FetchResult列表
        """
        results = []
        for i, url in enumerate(urls, 1):
            logger.info(f"抓取进度: {i}/{len(urls)} - {url}")
            result = self.fetch(url)
            results.append(result)
        return results

    def close(self):
        """关闭客户端"""
        if self._client:
            self._client.close()
            self._client = None
