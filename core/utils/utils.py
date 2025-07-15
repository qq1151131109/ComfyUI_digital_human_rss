#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
工具类函数模块
包含JSON处理、文本清理等通用工具函数
"""
import json
import re
from typing import Dict, List, Optional, Any
from core.logger.logger_config import get_logger

logger = get_logger("utils")


def clean_json_string(json_str: str) -> str:
    """清理JSON字符串，移除markdown代码块标记"""
    if not json_str:
        return ""
    # 移除markdown代码块标记
    json_str = re.sub(r'^```json\s*', '', json_str, flags=re.IGNORECASE | re.MULTILINE)
    json_str = re.sub(r'^```\s*', '', json_str, flags=re.IGNORECASE | re.MULTILINE)
    json_str = re.sub(r'```$', '', json_str, flags=re.MULTILINE)
    # 移除开头的"json"标记
    json_str = re.sub(r'^json\s*', '', json_str, flags=re.IGNORECASE | re.MULTILINE)
    # 清理多余空白
    json_str = json_str.strip()
    return json_str


def safe_json_parse(content: str, fallback: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """安全解析JSON"""
    if fallback is None:
        fallback = {"summary": "", "key_topics": [], "sentiment": "neutral"}
    
    # 移除markdown代码块标记
    content = re.sub(r'^```json\s*|^```\s*|```$', '', content, flags=re.IGNORECASE | re.MULTILINE)
    content = content.strip()
    
    try:
        return json.loads(content)
    except Exception:
        match = re.search(r'\{[\s\S]*\}', content)
        if match:
            try:
                return json.loads(match.group())
            except Exception:
                pass
    
    logger.warning(f"Failed to parse JSON, using fallback value. Original content snippet: {content[:300]}")
    return fallback


def clean_text_content(text: str) -> str:
    """清理文本内容"""
    if not text:
        return ""
    
    # 移除HTML标签
    text = re.sub(r'<[^>]+>', '', text)
    # 合并多个空白字符
    text = re.sub(r'\s+', ' ', text)
    # 保留中文、英文、数字、标点符号等有效字符
    text = re.sub(r'[^\u4e00-\u9fff\w\s.,!?;:()\[\]{}""\'\'\-–—…]', '', text)
    # 清理重复的标点符号
    text = re.sub(r'[.,!?;:]{2,}', '.', text)
    # 清理重复的括号和引号
    text = re.sub(r'[()\[\]{}""'']{2,}', '', text)
    
    return text.strip()


def validate_url(url: str) -> bool:
    """验证URL格式"""
    if not url:
        return False
    
    # 简单的URL格式验证
    url_pattern = re.compile(
        r'^https?://'  # http:// 或 https://
        r'(?:(?:[A-Z0-9](?:[A-Z0-9-]{0,61}[A-Z0-9])?\.)+[A-Z]{2,6}\.?|'  # 域名
        r'localhost|'  # localhost
        r'\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3})'  # IP地址
        r'(?::\d+)?'  # 可选的端口号
        r'(?:/?|[/?]\S+)$', re.IGNORECASE)
    
    return bool(url_pattern.match(url))


def sanitize_filename(filename: str) -> str:
    """清理文件名，移除不安全的字符"""
    if not filename:
        return "unnamed"
    
    # 移除或替换不安全的字符
    filename = re.sub(r'[<>:"/\\|?*]', '_', filename)
    # 移除多余的空格和点
    filename = re.sub(r'\s+', ' ', filename)
    filename = filename.strip(' .')
    # 限制长度
    if len(filename) > 255:
        filename = filename[:255]
    
    return filename or "unnamed"


def format_duration(seconds: int) -> str:
    """格式化时长"""
    if seconds < 60:
        return f"{seconds}秒"
    elif seconds < 3600:
        minutes = seconds // 60
        remaining_seconds = seconds % 60
        return f"{minutes}分{remaining_seconds}秒"
    else:
        hours = seconds // 3600
        remaining_minutes = (seconds % 3600) // 60
        return f"{hours}小时{remaining_minutes}分"


def truncate_text(text: str, max_length: int = 100, suffix: str = "...") -> str:
    """截断文本"""
    if not text or len(text) <= max_length:
        return text
    
    return text[:max_length - len(suffix)] + suffix


def extract_keywords(text: str, max_keywords: int = 10) -> List[str]:
    """提取关键词"""
    if not text:
        return []
    
    # 移除标点符号和特殊字符
    cleaned_text = re.sub(r'[^\w\s]', '', text.lower())
    words = cleaned_text.split()
    
    # 简单的词频统计
    word_count = {}
    for word in words:
        if len(word) > 2:  # 忽略太短的词
            word_count[word] = word_count.get(word, 0) + 1
    
    # 按频率排序并返回前N个
    sorted_words = sorted(word_count.items(), key=lambda x: x[1], reverse=True)
    return [word for word, count in sorted_words[:max_keywords]]


def merge_dicts(dict1: Dict[str, Any], dict2: Dict[str, Any]) -> Dict[str, Any]:
    """合并两个字典，dict2的值会覆盖dict1的值"""
    result = dict1.copy()
    result.update(dict2)
    return result


def safe_get_nested(data: Dict[str, Any], keys: List[str], default: Any = None) -> Any:
    """安全获取嵌套字典的值"""
    current = data
    for key in keys:
        if isinstance(current, dict) and key in current:
            current = current[key]
        else:
            return default
    return current


def is_valid_json(data: str) -> bool:
    """检查字符串是否为有效的JSON"""
    try:
        json.loads(data)
        return True
    except (json.JSONDecodeError, TypeError):
        return False


def normalize_whitespace(text: str) -> str:
    """标准化空白字符"""
    if not text:
        return ""
    
    # 将所有空白字符替换为单个空格
    text = re.sub(r'\s+', ' ', text)
    return text.strip()


def remove_html_tags(text: str) -> str:
    """移除HTML标签"""
    if not text:
        return ""
    
    # 移除HTML标签
    text = re.sub(r'<[^>]+>', '', text)
    # 解码HTML实体
    text = text.replace('&amp;', '&')
    text = text.replace('&lt;', '<')
    text = text.replace('&gt;', '>')
    text = text.replace('&quot;', '"')
    text = text.replace('&#39;', "'")
    text = text.replace('&nbsp;', ' ')
    
    return text.strip() 