"""
ComfyUI节点基类
提供共同的功能和接口
"""

import json
import logging
from typing import Any, Dict, List, Optional, Union
from core.logger.logger_config import get_logger

class BaseDigitalHumanNode:
    """数字人RSS节点基类"""
    
    def __init__(self):
        self.logger = get_logger(self.__class__.__name__)
    
    @classmethod
    def INPUT_TYPES(cls):
        """子类需要重写此方法定义输入类型"""
        return {}
    
    @classmethod  
    def OUTPUT_TYPES(cls):
        """子类需要重写此方法定义输出类型"""
        return ()
    
    CATEGORY = "Digital Human RSS"
    FUNCTION = "process"
    
    def process(self, *args, **kwargs):
        """子类需要重写此方法实现具体功能"""
        raise NotImplementedError("Subclass must implement process method")
    
    def safe_json_loads(self, json_str: str) -> Dict[str, Any]:
        """安全的JSON解析"""
        try:
            if isinstance(json_str, dict):
                return json_str
            return json.loads(json_str)
        except (json.JSONDecodeError, TypeError) as e:
            self.logger.error(f"JSON解析失败: {e}")
            return {}
    
    def validate_required_inputs(self, inputs: Dict[str, Any], required_keys: List[str]) -> bool:
        """验证必需的输入参数"""
        for key in required_keys:
            if key not in inputs or inputs[key] is None:
                self.logger.error(f"缺少必需的输入参数: {key}")
                return False
        return True
    
    def log_process_start(self, node_name: str, inputs: Dict[str, Any]):
        """记录处理开始"""
        self.logger.info(f"{node_name} 开始处理, 输入: {list(inputs.keys())}")
    
    def log_process_end(self, node_name: str, success: bool = True):
        """记录处理结束"""
        status = "成功" if success else "失败"
        self.logger.info(f"{node_name} 处理{status}")
    
    def handle_error(self, error: Exception, context: str = "") -> Dict[str, Any]:
        """统一的错误处理"""
        error_msg = f"{context}: {str(error)}" if context else str(error)
        self.logger.error(error_msg)
        return {
            "error": error_msg,
            "success": False
        }