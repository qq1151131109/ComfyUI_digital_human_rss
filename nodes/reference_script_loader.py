"""
参考脚本加载节点
从配置文件或用户输入加载不同风格的参考脚本
"""

import json
import os
from typing import Dict, Any, Tuple

from .base_node import BaseDigitalHumanNode
from core.script.template_script import get_script_text


class ReferenceScriptLoader(BaseDigitalHumanNode):
    """参考脚本加载节点"""
    
    SCRIPT_STYLES = ["default", "formal", "conversational", "breaking"]
    
    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "script_style": (cls.SCRIPT_STYLES, {
                    "default": "default",
                    "tooltip": "预设的脚本风格"
                }),
            },
            "optional": {
                "custom_script": ("STRING", {
                    "default": "",
                    "multiline": True,
                    "placeholder": "可选：输入自定义参考脚本（将覆盖预设风格）"
                }),
                "load_from_file": ("BOOLEAN", {
                    "default": True,
                    "label_on": "从配置文件加载",
                    "label_off": "仅使用内置脚本"
                }),
                "config_file_path": ("STRING", {
                    "default": "config/reference_scripts.json",
                    "multiline": False,
                    "placeholder": "参考脚本配置文件路径"
                })
            }
        }
    
    RETURN_TYPES = ("REFERENCE_SCRIPT",)
    RETURN_NAMES = ("reference_script",)
    
    def process(self, script_style: str, custom_script: str = "", 
                load_from_file: bool = True, 
                config_file_path: str = "config/reference_scripts.json") -> Tuple[Dict[str, Any]]:
        """处理参考脚本加载"""
        
        self.log_process_start("Reference Script Loader", {
            "script_style": script_style,
            "has_custom_script": bool(custom_script.strip()),
            "load_from_file": load_from_file,
            "config_file_path": config_file_path
        })
        
        try:
            # 如果提供了自定义脚本，优先使用
            if custom_script.strip():
                result = {
                    "content": custom_script.strip(),
                    "style": "custom",
                    "source": "user_input",
                    "description": "用户自定义参考脚本",
                    "word_count": len(custom_script.split()),
                    "success": True
                }
                
                self.logger.info("使用用户自定义参考脚本")
                self.log_process_end("Reference Script Loader", True)
                return (result,)
            
            # 尝试从配置文件加载
            if load_from_file:
                script_data = self._load_from_config_file(script_style, config_file_path)
                if script_data:
                    self.log_process_end("Reference Script Loader", True)
                    return (script_data,)
            
            # 回退到内置脚本
            script_data = self._load_builtin_script(script_style)
            self.log_process_end("Reference Script Loader", True)
            return (script_data,)
            
        except Exception as e:
            error_result = self.handle_error(e, "参考脚本加载失败")
            return (error_result,)
    
    def _load_from_config_file(self, style: str, config_path: str) -> Dict[str, Any]:
        """从配置文件加载参考脚本"""
        
        try:
            # 构建完整路径
            if not os.path.isabs(config_path):
                # 相对路径，基于当前工作目录
                base_dir = os.getcwd()
                full_path = os.path.join(base_dir, config_path)
            else:
                full_path = config_path
            
            self.logger.info(f"尝试从配置文件加载脚本: {full_path}")
            
            if not os.path.exists(full_path):
                self.logger.warning(f"配置文件不存在: {full_path}")
                return None
            
            with open(full_path, 'r', encoding='utf-8') as f:
                reference_configs = json.load(f)
            
            # 获取指定风格的脚本
            if style in reference_configs:
                config = reference_configs[style]
                
                result = {
                    "content": config.get("content", ""),
                    "style": style,
                    "source": "config_file",
                    "description": config.get("description", f"{style.title()} style script"),
                    "characteristics": config.get("characteristics", []),
                    "word_count": len(config.get("content", "").split()),
                    "config_file": full_path,
                    "success": True
                }
                
                self.logger.info(f"成功从配置文件加载 {style} 风格脚本")
                return result
            else:
                self.logger.warning(f"配置文件中未找到风格: {style}")
                # 尝试加载默认风格
                if "default" in reference_configs:
                    default_config = reference_configs["default"]
                    result = {
                        "content": default_config.get("content", ""),
                        "style": "default",
                        "source": "config_file_fallback",
                        "description": f"Fallback to default style (requested: {style})",
                        "characteristics": default_config.get("characteristics", []),
                        "word_count": len(default_config.get("content", "").split()),
                        "config_file": full_path,
                        "success": True
                    }
                    
                    self.logger.info(f"使用默认风格作为 {style} 的回退")
                    return result
                
                return None
                
        except json.JSONDecodeError as e:
            self.logger.error(f"配置文件JSON格式错误: {e}")
            return None
        except Exception as e:
            self.logger.error(f"从配置文件加载脚本失败: {e}")
            return None
    
    def _load_builtin_script(self, style: str) -> Dict[str, Any]:
        """加载内置参考脚本"""
        
        try:
            # 使用原始系统的内置脚本
            builtin_content = get_script_text()
            
            # 根据风格调整描述
            style_descriptions = {
                "default": "标准播报风格，平衡专业性和可读性",
                "formal": "正式、权威的新闻播报风格，适合严肃新闻",
                "conversational": "轻松、对话式的播报风格，更贴近观众", 
                "breaking": "紧急突发新闻的播报风格，强调紧迫性"
            }
            
            result = {
                "content": builtin_content,
                "style": style,
                "source": "builtin",
                "description": style_descriptions.get(style, "内置参考脚本"),
                "characteristics": self._get_style_characteristics(style),
                "word_count": len(builtin_content.split()),
                "success": True
            }
            
            self.logger.info(f"使用内置脚本 ({style} 风格)")
            return result
            
        except Exception as e:
            self.logger.error(f"加载内置脚本失败: {e}")
            
            # 最后的回退：返回最小化的脚本
            fallback_content = (
                "Good evening, and welcome to today's news. "
                "Here are the top stories making headlines today. "
                "[Main news content will be inserted here] "
                "That's all for now. Thank you for watching, and have a good evening."
            )
            
            return {
                "content": fallback_content,
                "style": "minimal",
                "source": "emergency_fallback",
                "description": "紧急回退脚本",
                "characteristics": ["minimal", "safe"],
                "word_count": len(fallback_content.split()),
                "success": True
            }
    
    def _get_style_characteristics(self, style: str) -> list:
        """获取风格特征"""
        
        style_characteristics = {
            "default": [
                "professional", "balanced", "informative", "clear", "neutral"
            ],
            "formal": [
                "authoritative", "serious", "official", "structured", "traditional"
            ],
            "conversational": [
                "friendly", "approachable", "casual", "engaging", "relatable"
            ],
            "breaking": [
                "urgent", "immediate", "attention-grabbing", "concise", "dramatic"
            ]
        }
        
        return style_characteristics.get(style, ["standard"])
    
    def _validate_script_content(self, content: str) -> bool:
        """验证脚本内容的有效性"""
        
        if not content or not content.strip():
            return False
        
        # 检查最小长度
        if len(content.strip()) < 50:
            self.logger.warning("脚本内容过短")
            return False
        
        # 检查是否包含基本的脚本结构标识
        has_structure = any(marker in content.lower() for marker in [
            "news", "today", "story", "report", "welcome", "evening", 
            "morning", "broadcast", "headlines"
        ])
        
        if not has_structure:
            self.logger.warning("脚本内容可能不是新闻播报脚本")
            # 不直接返回False，因为可能是其他语言的脚本
        
        return True
    
    def get_available_styles(self, config_file_path: str = "config/reference_scripts.json") -> Dict[str, Any]:
        """获取可用的脚本风格列表"""
        
        try:
            available_styles = {
                "builtin": self.SCRIPT_STYLES.copy(),
                "from_config": []
            }
            
            # 尝试从配置文件读取可用风格
            if not os.path.isabs(config_file_path):
                base_dir = os.getcwd()
                full_path = os.path.join(base_dir, config_file_path)
            else:
                full_path = config_file_path
            
            if os.path.exists(full_path):
                with open(full_path, 'r', encoding='utf-8') as f:
                    reference_configs = json.load(f)
                
                available_styles["from_config"] = list(reference_configs.keys())
                
                # 添加描述信息
                style_info = {}
                for style, config in reference_configs.items():
                    style_info[style] = {
                        "description": config.get("description", ""),
                        "word_count": len(config.get("content", "").split()),
                        "characteristics": config.get("characteristics", [])
                    }
                
                available_styles["style_info"] = style_info
            
            return available_styles
            
        except Exception as e:
            self.logger.error(f"获取可用风格列表失败: {e}")
            return {
                "builtin": self.SCRIPT_STYLES.copy(),
                "from_config": [],
                "error": str(e)
            }