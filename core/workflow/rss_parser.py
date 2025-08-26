#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Comprehensive RSS Parser
全量RSS解析器 - 支持并发解析、错误恢复、内容清理
"""
import json
import time
import asyncio
import aiohttp
import feedparser
import urllib.request
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass

from core.logger.logger_config import get_logger
from core.models.smart_workflow_state import NewsItem
from core.utils.utils import clean_text_content

logger = get_logger("rss_parser")


@dataclass
class RSSSourceConfig:
    """RSS源配置"""
    name: str
    link: str
    category: str
    priority: int = 1  # 优先级：1=高，2=中，3=低
    timeout: int = 30
    max_news: int = 10
    retry_count: int = 3


@dataclass
class ParsingResult:
    """解析结果"""
    source_config: RSSSourceConfig
    news_items: List[NewsItem]
    success: bool
    error_message: Optional[str] = None
    parsing_time: float = 0.0
    news_count: int = 0


class ComprehensiveRSSParser:
    """全量RSS解析器"""
    
    def __init__(self, config_path: str = "config/rss.json"):
        """
        初始化RSS解析器
        
        Args:
            config_path: RSS配置文件路径
        """
        self.config_path = config_path
        self.rss_sources: List[RSSSourceConfig] = []
        self.request_headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36',
            'Accept': 'application/rss+xml, application/xml, text/xml, application/atom+xml',
            'Accept-Language': 'en-US,en;q=0.9,zh-CN;q=0.8,zh;q=0.7',
            'Accept-Encoding': 'gzip, deflate, br',
            'Connection': 'keep-alive',
            'Cache-Control': 'max-age=0'
        }
        self._load_rss_config()
    
    def _load_rss_config(self):
        """加载RSS配置"""
        try:
            with open(self.config_path, 'r', encoding='utf-8') as f:
                rss_config = json.load(f)
            
            self.rss_sources = []
            priority_map = {
                "International News": 1,
                "Defense": 1,
                "Technology": 1,
                "Science": 2,
                "Health & Medicine": 2,
                "Business & Finance": 2,
                "Politics": 1,
                "Environment": 2,
                "Education": 3,
                "Sports": 3,
                "Entertainment": 3
            }
            
            for category, sources in rss_config.items():
                category_priority = priority_map.get(category, 2)
                
                for source in sources:
                    self.rss_sources.append(RSSSourceConfig(
                        name=source['name'],
                        link=source['link'],
                        category=category,
                        priority=category_priority,
                        timeout=30,
                        max_news=10
                    ))
            
            # 按优先级排序
            self.rss_sources.sort(key=lambda x: x.priority)
            logger.info(f"Loaded {len(self.rss_sources)} RSS sources from {len(rss_config)} categories")
            
        except Exception as e:
            logger.error(f"Failed to load RSS config: {e}")
            raise
    
    def parse_all_sources(self, 
                         max_sources: Optional[int] = None,
                         max_workers: int = 10,
                         timeout_per_source: int = 30) -> Tuple[List[NewsItem], Dict]:
        """
        并发解析所有RSS源
        
        Args:
            max_sources: 最大源数量限制
            max_workers: 最大并发数
            timeout_per_source: 每个源的超时时间
            
        Returns:
            Tuple[List[NewsItem], Dict]: (新闻列表, 统计信息)
        """
        start_time = time.time()
        logger.info(f"Starting comprehensive RSS parsing - max_sources: {max_sources}, max_workers: {max_workers}")
        
        # 选择要解析的源
        sources_to_parse = self.rss_sources
        if max_sources:
            sources_to_parse = sources_to_parse[:max_sources]
        
        all_news = []
        parsing_results = []
        
        # 使用线程池进行并发解析
        with ThreadPoolExecutor(max_workers=max_workers) as executor:
            # 提交所有解析任务
            future_to_source = {
                executor.submit(self._parse_single_source, source, timeout_per_source): source 
                for source in sources_to_parse
            }
            
            # 收集结果
            for future in as_completed(future_to_source):
                source = future_to_source[future]
                try:
                    result = future.result()
                    parsing_results.append(result)
                    
                    if result.success and result.news_items:
                        all_news.extend(result.news_items)
                        logger.debug(f"Successfully parsed {result.news_count} news from {source.name}")
                    else:
                        logger.warning(f"Failed to parse {source.name}: {result.error_message}")
                        
                except Exception as e:
                    logger.error(f"Exception parsing {source.name}: {e}")
                    parsing_results.append(ParsingResult(
                        source_config=source,
                        news_items=[],
                        success=False,
                        error_message=str(e)
                    ))
        
        # 计算统计信息
        total_time = time.time() - start_time
        successful_sources = sum(1 for r in parsing_results if r.success)
        failed_sources = len(parsing_results) - successful_sources
        
        statistics = {
            "total_sources": len(sources_to_parse),
            "successful_sources": successful_sources,
            "failed_sources": failed_sources,
            "success_rate": successful_sources / len(sources_to_parse) if sources_to_parse else 0,
            "total_news_found": len(all_news),
            "total_parsing_time": total_time,
            "average_time_per_source": total_time / len(sources_to_parse) if sources_to_parse else 0,
            "news_per_source": len(all_news) / successful_sources if successful_sources > 0 else 0,
            "category_breakdown": self._calculate_category_breakdown(parsing_results),
            "error_summary": self._summarize_errors(parsing_results)
        }
        
        logger.info(f"RSS parsing completed - {len(all_news)} news from {successful_sources}/{len(sources_to_parse)} sources in {total_time:.2f}s")
        return all_news, statistics
    
    def _parse_single_source(self, source: RSSSourceConfig, timeout: int) -> ParsingResult:
        """
        解析单个RSS源
        
        Args:
            source: RSS源配置
            timeout: 超时时间
            
        Returns:
            ParsingResult: 解析结果
        """
        start_time = time.time()
        
        for attempt in range(source.retry_count):
            try:
                logger.debug(f"Parsing {source.name} (attempt {attempt + 1})")
                
                # 创建请求
                request = urllib.request.Request(source.link, headers=self.request_headers)
                
                # 获取RSS内容
                with urllib.request.urlopen(request, timeout=timeout) as response:
                    if response.status != 200:
                        raise Exception(f"HTTP {response.status}")
                    
                    content = response.read()
                    
                    # 尝试解码
                    try:
                        content_str = content.decode('utf-8')
                    except UnicodeDecodeError:
                        content_str = content.decode('latin-1')
                
                # 解析RSS
                feed = feedparser.parse(content_str)
                
                if hasattr(feed, 'bozo') and feed.bozo and feed.bozo_exception:
                    logger.warning(f"RSS parsing warning for {source.name}: {feed.bozo_exception}")
                
                # 提取新闻条目
                news_items = self._extract_news_items(feed, source)
                
                parsing_time = time.time() - start_time
                
                return ParsingResult(
                    source_config=source,
                    news_items=news_items,
                    success=True,
                    parsing_time=parsing_time,
                    news_count=len(news_items)
                )
                
            except Exception as e:
                logger.warning(f"Attempt {attempt + 1} failed for {source.name}: {e}")
                if attempt == source.retry_count - 1:  # 最后一次尝试
                    parsing_time = time.time() - start_time
                    return ParsingResult(
                        source_config=source,
                        news_items=[],
                        success=False,
                        error_message=str(e),
                        parsing_time=parsing_time
                    )
                else:
                    time.sleep(2 ** attempt)  # 指数退避
        
        # 不应该到达这里
        return ParsingResult(
            source_config=source,
            news_items=[],
            success=False,
            error_message="All retry attempts failed"
        )
    
    def _extract_news_items(self, feed, source: RSSSourceConfig) -> List[NewsItem]:
        """
        从RSS feed中提取新闻条目
        
        Args:
            feed: feedparser解析的feed对象
            source: RSS源配置
            
        Returns:
            List[NewsItem]: 新闻条目列表
        """
        news_items = []
        
        if not hasattr(feed, 'entries') or not feed.entries:
            return news_items
        
        for entry in feed.entries[:source.max_news]:
            try:
                # 提取内容
                content_value = ""
                if hasattr(entry, 'content') and entry.content:
                    content_list = entry.content
                    if content_list and len(content_list) > 0:
                        content_value = content_list[0].value if hasattr(content_list[0], 'value') else str(content_list[0])
                elif hasattr(entry, 'description'):
                    content_value = entry.description
                
                # 清理和处理文本
                title = clean_text_content(getattr(entry, 'title', ''))
                summary = clean_text_content(getattr(entry, 'summary', ''))
                content = clean_text_content(content_value)
                
                # 处理发布时间
                published = getattr(entry, 'published', '')
                if hasattr(entry, 'published_parsed') and entry.published_parsed:
                    try:
                        published = datetime(*entry.published_parsed[:6]).isoformat()
                    except:
                        published = str(published)
                
                # 构建完整文本用于分析
                full_text_parts = [title]
                if summary and summary != title:
                    full_text_parts.append(summary)
                if content and content != summary and content != title:
                    full_text_parts.append(content)
                full_text = " ".join(full_text_parts)
                
                # 过滤掉内容太少的新闻
                if len(full_text.strip()) < 50:
                    continue
                
                # 创建新闻条目
                news_item = NewsItem(
                    title=title,
                    summary=summary,
                    content=content,
                    link=getattr(entry, 'link', ''),
                    published=published,
                    source_name=source.name,
                    source_category=source.category,
                    source_link=source.link,
                    full_text=full_text
                )
                
                news_items.append(news_item)
                
            except Exception as e:
                logger.warning(f"Error extracting news item from {source.name}: {e}")
                continue
        
        return news_items
    
    def _calculate_category_breakdown(self, parsing_results: List[ParsingResult]) -> Dict:
        """计算分类统计"""
        category_stats = {}
        
        for result in parsing_results:
            category = result.source_config.category
            if category not in category_stats:
                category_stats[category] = {
                    "total_sources": 0,
                    "successful_sources": 0,
                    "total_news": 0,
                    "success_rate": 0.0
                }
            
            category_stats[category]["total_sources"] += 1
            if result.success:
                category_stats[category]["successful_sources"] += 1
                category_stats[category]["total_news"] += result.news_count
        
        # 计算成功率
        for category, stats in category_stats.items():
            if stats["total_sources"] > 0:
                stats["success_rate"] = stats["successful_sources"] / stats["total_sources"]
        
        return category_stats
    
    def _summarize_errors(self, parsing_results: List[ParsingResult]) -> Dict:
        """汇总错误信息"""
        error_types = {}
        failed_sources = []
        
        for result in parsing_results:
            if not result.success and result.error_message:
                error_msg = result.error_message
                
                # 分类错误类型
                if "timeout" in error_msg.lower():
                    error_type = "timeout"
                elif "http" in error_msg.lower():
                    error_type = "http_error"
                elif "parse" in error_msg.lower() or "xml" in error_msg.lower():
                    error_type = "parsing_error"
                elif "decode" in error_msg.lower() or "encoding" in error_msg.lower():
                    error_type = "encoding_error"
                else:
                    error_type = "other"
                
                if error_type not in error_types:
                    error_types[error_type] = 0
                error_types[error_type] += 1
                
                failed_sources.append({
                    "source": result.source_config.name,
                    "category": result.source_config.category,
                    "error": error_msg
                })
        
        return {
            "error_types": error_types,
            "failed_sources": failed_sources[:10]  # 只保留前10个失败的源
        }
    
    async def parse_all_sources_async(self, 
                                     max_sources: Optional[int] = None,
                                     max_concurrent: int = 10,
                                     timeout_per_source: int = 30) -> Tuple[List[NewsItem], Dict]:
        """
        异步解析所有RSS源
        
        Args:
            max_sources: 最大源数量限制
            max_concurrent: 最大并发数
            timeout_per_source: 每个源的超时时间
            
        Returns:
            Tuple[List[NewsItem], Dict]: (新闻列表, 统计信息)
        """
        start_time = time.time()
        logger.info(f"Starting async RSS parsing - max_sources: {max_sources}, max_concurrent: {max_concurrent}")
        
        # 选择要解析的源
        sources_to_parse = self.rss_sources
        if max_sources:
            sources_to_parse = sources_to_parse[:max_sources]
        
        all_news = []
        parsing_results = []
        
        # 创建信号量控制并发数
        semaphore = asyncio.Semaphore(max_concurrent)
        
        # 创建HTTP客户端会话
        timeout = aiohttp.ClientTimeout(total=timeout_per_source)
        async with aiohttp.ClientSession(timeout=timeout, headers=self.request_headers) as session:
            
            # 创建所有任务
            tasks = [
                self._parse_single_source_async(session, source, semaphore)
                for source in sources_to_parse
            ]
            
            # 并发执行所有任务
            parsing_results = await asyncio.gather(*tasks, return_exceptions=True)
            
            # 处理结果和异常
            processed_results = []
            for i, result in enumerate(parsing_results):
                if isinstance(result, Exception):
                    logger.error(f"Exception in async parsing {sources_to_parse[i].name}: {result}")
                    processed_results.append(ParsingResult(
                        source_config=sources_to_parse[i],
                        news_items=[],
                        success=False,
                        error_message=str(result)
                    ))
                else:
                    processed_results.append(result)
                    if result.success and result.news_items:
                        all_news.extend(result.news_items)
        
        # 计算统计信息
        total_time = time.time() - start_time
        successful_sources = sum(1 for r in processed_results if r.success)
        
        statistics = {
            "total_sources": len(sources_to_parse),
            "successful_sources": successful_sources,
            "failed_sources": len(processed_results) - successful_sources,
            "success_rate": successful_sources / len(sources_to_parse) if sources_to_parse else 0,
            "total_news_found": len(all_news),
            "total_parsing_time": total_time,
            "average_time_per_source": total_time / len(sources_to_parse) if sources_to_parse else 0,
            "news_per_source": len(all_news) / successful_sources if successful_sources > 0 else 0,
            "category_breakdown": self._calculate_category_breakdown(processed_results),
            "error_summary": self._summarize_errors(processed_results)
        }
        
        logger.info(f"Async RSS parsing completed - {len(all_news)} news from {successful_sources}/{len(sources_to_parse)} sources in {total_time:.2f}s")
        return all_news, statistics
    
    async def _parse_single_source_async(self, 
                                        session: aiohttp.ClientSession,
                                        source: RSSSourceConfig, 
                                        semaphore: asyncio.Semaphore) -> ParsingResult:
        """
        异步解析单个RSS源
        
        Args:
            session: HTTP客户端会话
            source: RSS源配置
            semaphore: 并发控制信号量
            
        Returns:
            ParsingResult: 解析结果
        """
        async with semaphore:  # 限制并发数
            start_time = time.time()
            
            for attempt in range(source.retry_count):
                try:
                    logger.debug(f"Async parsing {source.name} (attempt {attempt + 1})")
                    
                    # 异步获取RSS内容
                    async with session.get(source.link) as response:
                        if response.status != 200:
                            raise Exception(f"HTTP {response.status}")
                        
                        content = await response.text()
                    
                    # 解析RSS（这部分仍然是同步的，因为feedparser不是异步的）
                    feed = feedparser.parse(content)
                    
                    if hasattr(feed, 'bozo') and feed.bozo and feed.bozo_exception:
                        logger.warning(f"RSS parsing warning for {source.name}: {feed.bozo_exception}")
                    
                    # 提取新闻条目
                    news_items = self._extract_news_items(feed, source)
                    
                    parsing_time = time.time() - start_time
                    
                    return ParsingResult(
                        source_config=source,
                        news_items=news_items,
                        success=True,
                        parsing_time=parsing_time,
                        news_count=len(news_items)
                    )
                    
                except Exception as e:
                    logger.warning(f"Async attempt {attempt + 1} failed for {source.name}: {e}")
                    if attempt == source.retry_count - 1:  # 最后一次尝试
                        parsing_time = time.time() - start_time
                        return ParsingResult(
                            source_config=source,
                            news_items=[],
                            success=False,
                            error_message=str(e),
                            parsing_time=parsing_time
                        )
                    else:
                        await asyncio.sleep(2 ** attempt)  # 异步指数退避
            
            # 不应该到达这里
            return ParsingResult(
                source_config=source,
                news_items=[],
                success=False,
                error_message="All async retry attempts failed"
            )
    
    def filter_news_by_freshness(self, news_items: List[NewsItem], max_age_days: int = 7) -> List[NewsItem]:
        """
        按时效性过滤新闻
        
        Args:
            news_items: 新闻条目列表
            max_age_days: 最大天数
            
        Returns:
            List[NewsItem]: 过滤后的新闻列表
        """
        cutoff_date = datetime.now() - timedelta(days=max_age_days)
        fresh_news = []
        
        for news in news_items:
            try:
                if news.published:
                    # 尝试解析发布时间
                    if isinstance(news.published, str):
                        try:
                            # 尝试ISO格式
                            pub_date = datetime.fromisoformat(news.published.replace('Z', '+00:00'))
                        except:
                            # 尝试其他常见格式
                            from dateutil import parser as date_parser
                            pub_date = date_parser.parse(news.published)
                    else:
                        pub_date = news.published
                    
                    # 检查是否在时效期内
                    if pub_date.replace(tzinfo=None) >= cutoff_date:
                        fresh_news.append(news)
                else:
                    # 如果没有发布时间，默认保留
                    fresh_news.append(news)
                    
            except Exception as e:
                logger.warning(f"Error parsing date for news: {news.title[:50]}... - {e}")
                # 解析失败的新闻也保留
                fresh_news.append(news)
        
        logger.info(f"Freshness filter: {len(fresh_news)}/{len(news_items)} news items are within {max_age_days} days")
        return fresh_news
    
    def deduplicate_news(self, news_items: List[NewsItem], similarity_threshold: float = 0.8) -> List[NewsItem]:
        """
        去重新闻（基于标题相似度）
        
        Args:
            news_items: 新闻条目列表
            similarity_threshold: 相似度阈值
            
        Returns:
            List[NewsItem]: 去重后的新闻列表
        """
        from difflib import SequenceMatcher
        
        unique_news = []
        
        for news in news_items:
            is_duplicate = False
            
            for existing_news in unique_news:
                # 计算标题相似度
                similarity = SequenceMatcher(None, news.title.lower(), existing_news.title.lower()).ratio()
                
                if similarity >= similarity_threshold:
                    is_duplicate = True
                    # 保留来源更权威的新闻（按优先级）
                    existing_priority = next((s.priority for s in self.rss_sources if s.name == existing_news.source_name), 3)
                    new_priority = next((s.priority for s in self.rss_sources if s.name == news.source_name), 3)
                    
                    if new_priority < existing_priority:  # 新闻源优先级更高
                        unique_news.remove(existing_news)
                        unique_news.append(news)
                    break
            
            if not is_duplicate:
                unique_news.append(news)
        
        logger.info(f"Deduplication: {len(unique_news)}/{len(news_items)} unique news items")
        return unique_news
    
    def get_source_statistics(self) -> Dict:
        """获取RSS源统计信息"""
        category_counts = {}
        priority_counts = {1: 0, 2: 0, 3: 0}
        
        for source in self.rss_sources:
            category_counts[source.category] = category_counts.get(source.category, 0) + 1
            priority_counts[source.priority] += 1
        
        return {
            "total_sources": len(self.rss_sources),
            "categories": len(category_counts),
            "category_breakdown": category_counts,
            "priority_breakdown": priority_counts,
            "high_priority_sources": priority_counts[1],
            "medium_priority_sources": priority_counts[2],
            "low_priority_sources": priority_counts[3]
        }