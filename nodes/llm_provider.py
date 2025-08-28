"""
LLM提供商节点
统一管理多个LLM提供商，包含智能配额管理和故障转移
"""

import os
from typing import Dict, Any, Tuple, Optional, List
from langchain_core.messages import BaseMessage
from datetime import datetime

from .base_node import BaseDigitalHumanNode
from core.workflow.quota_retry_manager import QuotaAwareWorkflow


class LLMProvider(BaseDigitalHumanNode):
    """LLM提供商配置节点"""
    
    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "primary_provider": (["openai", "anthropic", "google", "deepseek", "qwen"], {
                    "default": "openai"
                }),
                "language": (["English", "Chinese", "Japanese", "German", "French", 
                           "Spanish", "Korean", "Arabic", "Russian", "Dutch", 
                           "Italian", "Polish", "Portuguese"], {
                    "default": "English"
                }),
                "retry_config": (["default", "conservative", "aggressive", "quota_exceeded"], {
                    "default": "default"
                }),
            },
            "optional": {
                "max_retries": ("INT", {
                    "default": 3,
                    "min": 1,
                    "max": 10,
                    "step": 1
                }),
                "timeout": ("INT", {
                    "default": 120,
                    "min": 30,
                    "max": 300,
                    "step": 10,
                    "tooltip": "LLM调用超时时间（秒）"
                }),
                "fallback_providers": ("STRING", {
                    "default": "google,deepseek,qwen",
                    "multiline": False,
                    "placeholder": "备用提供商，逗号分隔"
                }),
                "custom_api_base": ("STRING", {
                    "default": "",
                    "multiline": False,
                    "placeholder": "自定义API基础URL（可选）"
                })
            }
        }
    
    RETURN_TYPES = ("LLM_PROVIDER",)
    RETURN_NAMES = ("llm_provider",)
    
    def process(self, primary_provider: str, language: str, retry_config: str,
                max_retries: int = 3, timeout: int = 120, 
                fallback_providers: str = "google,deepseek,qwen",
                custom_api_base: str = "") -> Tuple[Any]:
        """处理LLM提供商配置"""
        
        self.log_process_start("LLM Provider", {
            "primary_provider": primary_provider,
            "language": language,
            "retry_config": retry_config,
            "max_retries": max_retries,
            "timeout": timeout
        })
        
        try:
            # 创建LLM工作流实例
            llm_workflow = EnhancedLLMProvider(
                primary_provider=primary_provider,
                language=language,
                retry_config=retry_config,
                max_retries=max_retries,
                timeout=timeout,
                fallback_providers=fallback_providers.split(",") if fallback_providers else [],
                custom_api_base=custom_api_base.strip() if custom_api_base else None
            )
            
            # 验证配置
            config_valid = llm_workflow.validate_configuration()
            if not config_valid:
                return ({"error": "LLM configuration validation failed", "success": False},)
            
            self.log_process_end("LLM Provider", True)
            return (llm_workflow,)
            
        except Exception as e:
            error_result = self.handle_error(e, "LLM提供商配置失败")
            return (error_result,)


class EnhancedLLMProvider(QuotaAwareWorkflow):
    """增强的LLM提供商，继承配额管理功能"""
    
    def __init__(self, primary_provider: str = "openai", language: str = "English",
                 retry_config: str = "default", max_retries: int = 3, timeout: int = 120,
                 fallback_providers: Optional[List[str]] = None, 
                 custom_api_base: Optional[str] = None):
        """初始化LLM提供商"""
        
        super().__init__(language, retry_config)
        self.primary_provider = primary_provider
        self.max_retries = max_retries
        self.timeout = timeout
        self.fallback_providers = fallback_providers or ["google", "deepseek", "qwen"]
        self.custom_api_base = custom_api_base
        
        self.call_history = []  # 调用历史
        self.provider_status = {}  # 提供商状态
        
        self.logger.info(f"LLM Provider initialized: {primary_provider}, fallbacks: {self.fallback_providers}")
    
    def safe_llm_call(self, messages: List[BaseMessage], operation: str) -> Optional[BaseMessage]:
        """安全的LLM调用，包含重试和故障转移"""
        
        call_start_time = datetime.now()
        
        try:
            # 首先尝试主提供商
            response = self._try_provider_call(self.primary_provider, messages, operation)
            
            if response is not None:
                self._record_successful_call(self.primary_provider, operation, call_start_time)
                return response
            
            # 主提供商失败，尝试备用提供商
            for provider in self.fallback_providers:
                if provider == self.primary_provider:
                    continue
                
                self.logger.info(f"尝试备用提供商: {provider}")
                response = self._try_provider_call(provider, messages, operation)
                
                if response is not None:
                    self._record_successful_call(provider, operation, call_start_time)
                    return response
            
            # 所有提供商都失败
            self._record_failed_call(operation, call_start_time)
            self.logger.error(f"所有LLM提供商调用失败: {operation}")
            return None
            
        except Exception as e:
            self._record_failed_call(operation, call_start_time, str(e))
            self.logger.error(f"LLM调用异常: {e}")
            return None
    
    def _try_provider_call(self, provider: str, messages: List[BaseMessage], 
                          operation: str) -> Optional[BaseMessage]:
        """尝试单个提供商的调用"""
        
        try:
            # 使用父类的安全调用方法，但指定提供商
            original_config = self._get_current_config()
            self._set_provider_config(provider)
            
            response = super().safe_llm_call(messages, f"{operation} via {provider}")
            
            # 恢复原始配置
            self._restore_config(original_config)
            
            return response
            
        except Exception as e:
            self.logger.error(f"提供商 {provider} 调用失败: {e}")
            return None
    
    def _get_current_config(self) -> Dict[str, Any]:
        """获取当前配置快照"""
        return {
            "model": getattr(self, 'model', None),
            "client": getattr(self, 'client', None)
        }
    
    def _set_provider_config(self, provider: str):
        """设置指定提供商的配置"""
        # 这里需要根据具体的提供商设置相应的模型和客户端
        # 实际实现时需要根据core.workflow.quota_retry_manager的具体实现进行调整
        pass
    
    def _restore_config(self, config: Dict[str, Any]):
        """恢复配置"""
        for key, value in config.items():
            setattr(self, key, value)
    
    def _record_successful_call(self, provider: str, operation: str, start_time: datetime):
        """记录成功的调用"""
        duration = (datetime.now() - start_time).total_seconds()
        
        call_record = {
            "provider": provider,
            "operation": operation,
            "success": True,
            "duration": duration,
            "timestamp": datetime.now().isoformat()
        }
        
        self.call_history.append(call_record)
        
        # 更新提供商状态
        if provider not in self.provider_status:
            self.provider_status[provider] = {"success": 0, "failure": 0, "last_success": None}
        
        self.provider_status[provider]["success"] += 1
        self.provider_status[provider]["last_success"] = datetime.now().isoformat()
        
        self.logger.info(f"LLM调用成功: {provider} - {operation} ({duration:.2f}s)")
    
    def _record_failed_call(self, operation: str, start_time: datetime, error: str = ""):
        """记录失败的调用"""
        duration = (datetime.now() - start_time).total_seconds()
        
        call_record = {
            "provider": "all_failed",
            "operation": operation,
            "success": False,
            "duration": duration,
            "error": error,
            "timestamp": datetime.now().isoformat()
        }
        
        self.call_history.append(call_record)
        self.logger.error(f"LLM调用失败: {operation} ({duration:.2f}s) - {error}")
    
    def validate_configuration(self) -> bool:
        """验证LLM配置"""
        try:
            # 检查必要的环境变量
            required_env_vars = self._get_required_env_vars()
            missing_vars = []
            
            for var in required_env_vars:
                if not os.getenv(var):
                    missing_vars.append(var)
            
            if missing_vars:
                self.logger.warning(f"缺少环境变量: {missing_vars}")
                # 不直接失败，因为可能有备用提供商
            
            # 验证提供商可用性
            available_providers = self._check_provider_availability()
            
            if not available_providers:
                self.logger.error("没有可用的LLM提供商")
                return False
            
            self.logger.info(f"可用的LLM提供商: {available_providers}")
            return True
            
        except Exception as e:
            self.logger.error(f"LLM配置验证失败: {e}")
            return False
    
    def _get_required_env_vars(self) -> List[str]:
        """获取所需的环境变量列表"""
        provider_env_map = {
            "openai": ["OPENAI_API_KEY"],
            "anthropic": ["ANTHROPIC_API_KEY"],
            "google": ["GOOGLE_API_KEY"],
            "deepseek": ["DEEPSEEK_API_KEY"],
            "qwen": ["QWEN_API_KEY"]
        }
        
        all_providers = [self.primary_provider] + self.fallback_providers
        required_vars = []
        
        for provider in all_providers:
            if provider in provider_env_map:
                required_vars.extend(provider_env_map[provider])
        
        return list(set(required_vars))  # 去重
    
    def _check_provider_availability(self) -> List[str]:
        """检查提供商可用性"""
        available = []
        
        all_providers = [self.primary_provider] + self.fallback_providers
        
        for provider in all_providers:
            if self._is_provider_available(provider):
                available.append(provider)
        
        return available
    
    def _is_provider_available(self, provider: str) -> bool:
        """检查单个提供商是否可用"""
        try:
            # 简单的可用性检查，实际实现中可以发送测试请求
            provider_env_map = {
                "openai": "OPENAI_API_KEY",
                "anthropic": "ANTHROPIC_API_KEY", 
                "google": "GOOGLE_API_KEY",
                "deepseek": "DEEPSEEK_API_KEY",
                "qwen": "QWEN_API_KEY"
            }
            
            required_env = provider_env_map.get(provider)
            if required_env and os.getenv(required_env):
                return True
            
            return False
            
        except Exception:
            return False
    
    def get_statistics(self) -> Dict[str, Any]:
        """获取LLM调用统计信息"""
        total_calls = len(self.call_history)
        successful_calls = len([c for c in self.call_history if c["success"]])
        
        return {
            "total_calls": total_calls,
            "successful_calls": successful_calls,
            "success_rate": successful_calls / total_calls if total_calls > 0 else 0,
            "provider_status": self.provider_status,
            "recent_calls": self.call_history[-10:],  # 最近10次调用
            "configuration": {
                "primary_provider": self.primary_provider,
                "fallback_providers": self.fallback_providers,
                "max_retries": self.max_retries,
                "timeout": self.timeout
            }
        }