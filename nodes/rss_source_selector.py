"""
RSS源选择节点
从预设的175个新闻源中选择RSS源
"""

import json
import os
import random
from typing import Dict, Any, Tuple, List, Optional

from .base_node import BaseDigitalHumanNode


class RSSSourceSelector(BaseDigitalHumanNode):
    """RSS源选择节点"""
    
    # 预定义的新闻分类
    NEWS_CATEGORIES = [
        "International News", "Defense Security", "Space Exploration", 
        "Health Medicine", "Gaming Entertainment", "Books Literature",
        "Movies", "Technology", "Education", "US Politics",
        "Artificial Intelligence", "Stock Investment", "Automotive",
        "Legal Policy", "Science"
    ]
    
    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "selection_mode": (["category", "specific", "random", "custom"], {
                    "default": "category",
                    "tooltip": "选择模式：按分类、指定源、随机选择、自定义"
                }),
            },
            "optional": {
                "category": (cls.NEWS_CATEGORIES, {
                    "default": "International News",
                    "tooltip": "选择新闻分类（selection_mode=category时使用）"
                }),
                "source_index": ("INT", {
                    "default": 0,
                    "min": 0,
                    "max": 200,
                    "step": 1,
                    "tooltip": "指定源索引（selection_mode=specific时使用）"
                }),
                "custom_rss_url": ("STRING", {
                    "default": "",
                    "multiline": False,
                    "placeholder": "自定义RSS URL（selection_mode=custom时使用）"
                }),
                "custom_source_name": ("STRING", {
                    "default": "",
                    "multiline": False,
                    "placeholder": "自定义源名称（selection_mode=custom时使用）"
                }),
                "config_file_path": ("STRING", {
                    "default": "config/rss.json",
                    "multiline": False,
                    "placeholder": "RSS配置文件路径"
                }),
                "random_seed": ("INT", {
                    "default": -1,
                    "min": -1,
                    "max": 9999,
                    "step": 1,
                    "tooltip": "随机种子，-1为真随机"
                })
            }
        }
    
    RETURN_TYPES = ("RSS_SOURCE",)
    RETURN_NAMES = ("rss_source",)
    
    def process(self, selection_mode: str, category: str = "International News",
                source_index: int = 0, custom_rss_url: str = "",
                custom_source_name: str = "", 
                config_file_path: str = "config/rss.json",
                random_seed: int = -1) -> Tuple[Dict[str, Any]]:
        """处理RSS源选择"""
        
        self.log_process_start("RSS Source Selector", {
            "selection_mode": selection_mode,
            "category": category,
            "source_index": source_index,
            "has_custom_url": bool(custom_rss_url.strip()),
            "random_seed": random_seed
        })
        
        try:
            if selection_mode == "custom":
                # 自定义模式
                return self._handle_custom_source(custom_rss_url, custom_source_name)
            
            elif selection_mode == "random":
                # 随机选择模式
                return self._handle_random_selection(config_file_path, random_seed)
            
            elif selection_mode == "category":
                # 按分类选择模式
                return self._handle_category_selection(category, config_file_path)
            
            elif selection_mode == "specific":
                # 指定源模式
                return self._handle_specific_selection(source_index, config_file_path)
            
            else:
                return ({"error": f"Unknown selection mode: {selection_mode}", "success": False},)
            
        except Exception as e:
            error_result = self.handle_error(e, "RSS源选择失败")
            return (error_result,)
    
    def _handle_custom_source(self, rss_url: str, source_name: str) -> Tuple[Dict[str, Any]]:
        """处理自定义RSS源"""
        
        if not rss_url.strip():
            return ({"error": "Custom RSS URL is required", "success": False},)
        
        # 简单的URL验证
        if not (rss_url.startswith("http://") or rss_url.startswith("https://")):
            return ({"error": "Invalid RSS URL format", "success": False},)
        
        # 如果没有提供源名称，尝试从URL提取
        if not source_name.strip():
            source_name = self._extract_source_name_from_url(rss_url)
        
        result = {
            "rss_url": rss_url.strip(),
            "source_name": source_name.strip(),
            "category": "Custom",
            "selection_mode": "custom",
            "source_type": "user_defined",
            "success": True
        }
        
        self.logger.info(f"使用自定义RSS源: {source_name}")
        self.log_process_end("RSS Source Selector", True)
        return (result,)
    
    def _handle_random_selection(self, config_file_path: str, random_seed: int) -> Tuple[Dict[str, Any]]:
        """处理随机选择"""
        
        # 设置随机种子
        if random_seed >= 0:
            random.seed(random_seed)
        
        # 加载配置文件
        rss_config = self._load_rss_config(config_file_path)
        if not rss_config:
            return ({"error": "Failed to load RSS configuration", "success": False},)
        
        # 获取所有新闻源
        all_sources = self._get_all_sources_from_config(rss_config)
        if not all_sources:
            return ({"error": "No RSS sources found in configuration", "success": False},)
        
        # 随机选择一个源
        selected_source = random.choice(all_sources)
        
        result = {
            **selected_source,
            "selection_mode": "random",
            "total_available": len(all_sources),
            "random_seed": random_seed,
            "success": True
        }
        
        self.logger.info(f"随机选择RSS源: {selected_source['source_name']}")
        self.log_process_end("RSS Source Selector", True)
        return (result,)
    
    def _handle_category_selection(self, category: str, config_file_path: str) -> Tuple[Dict[str, Any]]:
        """处理按分类选择"""
        
        # 加载配置文件
        rss_config = self._load_rss_config(config_file_path)
        if not rss_config:
            return ({"error": "Failed to load RSS configuration", "success": False},)
        
        # 获取指定分类的源
        if category not in rss_config.get("news_sources", {}):
            return ({"error": f"Category '{category}' not found", "success": False},)
        
        category_sources = rss_config["news_sources"][category]
        if not category_sources:
            return ({"error": f"No sources found in category '{category}'", "success": False},)
        
        # 选择分类中的第一个源（也可以随机选择）
        selected_source_config = category_sources[0]
        
        result = {
            "rss_url": selected_source_config.get("link", ""),
            "source_name": selected_source_config.get("name", ""),
            "category": category,
            "selection_mode": "category",
            "category_size": len(category_sources),
            "source_index_in_category": 0,
            "success": True
        }
        
        self.logger.info(f"按分类选择RSS源: {category} - {result['source_name']}")
        self.log_process_end("RSS Source Selector", True)
        return (result,)
    
    def _handle_specific_selection(self, source_index: int, config_file_path: str) -> Tuple[Dict[str, Any]]:
        """处理指定源选择"""
        
        # 加载配置文件
        rss_config = self._load_rss_config(config_file_path)
        if not rss_config:
            return ({"error": "Failed to load RSS configuration", "success": False},)
        
        # 获取所有源
        all_sources = self._get_all_sources_from_config(rss_config)
        if not all_sources:
            return ({"error": "No RSS sources found", "success": False},)
        
        # 检查索引有效性
        if source_index < 0 or source_index >= len(all_sources):
            return ({"error": f"Source index {source_index} out of range (0-{len(all_sources)-1})", "success": False},)
        
        selected_source = all_sources[source_index]
        
        result = {
            **selected_source,
            "selection_mode": "specific",
            "source_index": source_index,
            "total_available": len(all_sources),
            "success": True
        }
        
        self.logger.info(f"指定选择RSS源 [{source_index}]: {selected_source['source_name']}")
        self.log_process_end("RSS Source Selector", True)
        return (result,)
    
    def _load_rss_config(self, config_path: str) -> Optional[Dict[str, Any]]:
        """加载RSS配置文件"""
        
        try:
            # 构建完整路径
            if not os.path.isabs(config_path):
                base_dir = os.getcwd()
                full_path = os.path.join(base_dir, config_path)
            else:
                full_path = config_path
            
            if not os.path.exists(full_path):
                self.logger.error(f"RSS配置文件不存在: {full_path}")
                return None
            
            with open(full_path, 'r', encoding='utf-8') as f:
                config = json.load(f)
            
            self.logger.info(f"成功加载RSS配置文件: {full_path}")
            return config
            
        except json.JSONDecodeError as e:
            self.logger.error(f"RSS配置文件JSON格式错误: {e}")
            return None
        except Exception as e:
            self.logger.error(f"加载RSS配置文件失败: {e}")
            return None
    
    def _get_all_sources_from_config(self, config: Dict[str, Any]) -> List[Dict[str, Any]]:
        """从配置中获取所有新闻源"""
        
        all_sources = []
        news_sources = config.get("news_sources", {})
        
        for category, sources in news_sources.items():
            for source in sources:
                source_info = {
                    "rss_url": source.get("link", ""),
                    "source_name": source.get("name", ""),
                    "category": category,
                    "source_type": "config_file"
                }
                all_sources.append(source_info)
        
        return all_sources
    
    def _extract_source_name_from_url(self, url: str) -> str:
        """从URL提取源名称"""
        
        try:
            # 简单的域名提取
            from urllib.parse import urlparse
            parsed = urlparse(url)
            domain = parsed.netloc
            
            # 移除 www. 前缀
            if domain.startswith("www."):
                domain = domain[4:]
            
            # 移除常见的后缀
            if domain.endswith(".com"):
                domain = domain[:-4]
            elif domain.endswith(".org"):
                domain = domain[:-4]
            elif domain.endswith(".net"):
                domain = domain[:-4]
            
            # 首字母大写
            return domain.title()
            
        except Exception:
            return "Custom RSS Source"
    
    def get_available_sources_info(self, config_file_path: str = "config/rss.json") -> Dict[str, Any]:
        """获取可用RSS源信息"""
        
        try:
            config = self._load_rss_config(config_file_path)
            if not config:
                return {"error": "Failed to load RSS configuration"}
            
            news_sources = config.get("news_sources", {})
            
            info = {
                "categories": list(news_sources.keys()),
                "category_counts": {cat: len(sources) for cat, sources in news_sources.items()},
                "total_sources": sum(len(sources) for sources in news_sources.values()),
                "sample_sources": {}
            }
            
            # 添加每个分类的示例源
            for category, sources in news_sources.items():
                if sources:
                    sample = sources[0]
                    info["sample_sources"][category] = {
                        "name": sample.get("name", ""),
                        "link": sample.get("link", "")
                    }
            
            return info
            
        except Exception as e:
            return {"error": str(e)}