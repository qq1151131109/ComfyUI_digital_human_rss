"""
RSS数据获取节点
从RSS源获取新闻数据并进行初步处理
"""

import time
import urllib.request
import feedparser
from datetime import datetime, timedelta
from dateutil import parser as date_parser
from typing import List, Dict, Any, Tuple

from .base_node import BaseDigitalHumanNode
from core.utils.utils import clean_text_content


class RSSFeedLoader(BaseDigitalHumanNode):
    """RSS数据获取节点"""
    
    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "rss_url": ("STRING", {
                    "default": "https://www.theguardian.com/world/rss",
                    "multiline": False,
                    "placeholder": "输入RSS链接"
                }),
                "source_name": ("STRING", {
                    "default": "The Guardian - World News",
                    "multiline": False,
                    "placeholder": "新闻源名称"
                }),
                "max_news_count": ("INT", {
                    "default": 10,
                    "min": 1,
                    "max": 50,
                    "step": 1
                }),
                "freshness_days": ("INT", {
                    "default": 10,
                    "min": 1,
                    "max": 30,
                    "step": 1
                }),
            }
        }
    
    RETURN_TYPES = ("RSS_DATA",)
    RETURN_NAMES = ("rss_data",)
    
    def process(self, rss_url: str, source_name: str, max_news_count: int = 10, 
                freshness_days: int = 10) -> Tuple[Dict[str, Any]]:
        """处理RSS数据获取"""
        
        self.log_process_start("RSS Feed Loader", {
            "rss_url": rss_url,
            "source_name": source_name,
            "max_news_count": max_news_count,
            "freshness_days": freshness_days
        })
        
        try:
            # 获取RSS数据
            raw_xml = self._fetch_rss_data(rss_url)
            if not raw_xml:
                return ({"error": "Failed to fetch RSS data", "success": False},)
            
            # 解析新闻内容
            news_list = self._parse_news_content(raw_xml, max_news_count)
            if not news_list:
                return ({"error": "No news found in RSS feed", "success": False},)
            
            # 检查新闻时效性
            fresh_news = self._check_news_freshness(news_list, freshness_days)
            if not fresh_news:
                return ({"error": f"All news are older than {freshness_days} days", "success": False},)
            
            # 构建输出数据
            result = {
                "rss_url": rss_url,
                "source_name": source_name,
                "news_list": fresh_news,
                "total_count": len(fresh_news),
                "success": True,
                "processed_at": datetime.now().isoformat()
            }
            
            self.log_process_end("RSS Feed Loader", True)
            return (result,)
            
        except Exception as e:
            error_result = self.handle_error(e, "RSS数据获取失败")
            return (error_result,)
    
    def _fetch_rss_data(self, rss_url: str, max_retries: int = 3, timeout: int = 30) -> str:
        """获取RSS数据"""
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        }
        
        for attempt in range(max_retries):
            try:
                request = urllib.request.Request(rss_url, headers=headers)
                with urllib.request.urlopen(request, timeout=timeout) as response:
                    if response.status == 200:
                        content = response.read().decode('utf-8')
                        self.logger.info(f"RSS数据获取成功: {rss_url}")
                        return content
                    else:
                        self.logger.error(f"请求失败, 状态码: {response.status}")
            except Exception as e:
                self.logger.warning(f"获取RSS数据失败 (尝试 {attempt + 1}/{max_retries}): {e}")
                if attempt < max_retries - 1:
                    time.sleep(2)
        
        return ""
    
    def _parse_news_content(self, raw_xml: str, max_count: int) -> List[Dict[str, str]]:
        """解析新闻内容"""
        try:
            feed = feedparser.parse(raw_xml)
            news_list = []
            
            for entry in feed.entries[:max_count]:
                # 提取内容
                content_value = ""
                if entry.get("content"):
                    content_list = entry.get("content")
                    if content_list and len(content_list) > 0 and content_list[0] is not None:
                        content_value = content_list[0].get("value", "")
                
                # 清理文本内容
                cleaned_title = clean_text_content(str(entry.get("title", "")))
                cleaned_summary = clean_text_content(str(entry.get("summary", "")))
                cleaned_content = clean_text_content(str(content_value))
                
                news = {
                    "title": cleaned_title,
                    "link": entry.get("link", ""),
                    "published": entry.get("published", ""),
                    "summary": cleaned_summary,
                    "content": cleaned_content
                }
                news_list.append(news)
            
            self.logger.info(f"解析得到 {len(news_list)} 条新闻")
            return news_list
            
        except Exception as e:
            self.logger.error(f"解析新闻内容失败: {e}")
            return []
    
    def _check_news_freshness(self, news_list: List[Dict[str, str]], 
                            freshness_days: int) -> List[Dict[str, str]]:
        """检查新闻时效性"""
        now = datetime.now()
        fresh_news = []
        
        for news in news_list:
            pub_str = news.get("published", "")
            try:
                pub_time = date_parser.parse(pub_str)
                if (now - pub_time) <= timedelta(days=freshness_days):
                    fresh_news.append(news)
            except Exception:
                # 如果解析失败，不过滤这条新闻
                fresh_news.append(news)
        
        self.logger.info(f"时效性检查: {len(fresh_news)}/{len(news_list)} 条新闻符合要求")
        return fresh_news