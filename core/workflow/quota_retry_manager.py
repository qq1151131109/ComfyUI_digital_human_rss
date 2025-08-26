#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Quota Retry Manager
Specially handles Gemini API quota limits and retry logic
"""
import re
import time
import random
from typing import Dict, List, Optional, Any
from langchain_core.messages import HumanMessage
from core.logger.logger_config import get_logger
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_openai import ChatOpenAI
from pydantic import SecretStr
# from langchain_google_vertexai import ChatVertexAI  # 已弃用，改用其他LLM提供商

from dotenv import load_dotenv
load_dotenv()

import os

logger = get_logger("quota_retry")

# Retry configuration
# DEFAULT_RETRY_CONFIG: Default retry strategy, suitable for most scenarios
DEFAULT_RETRY_CONFIG = {
    "llm_max_retries": 5,           # Maximum LLM retry attempts
    "llm_base_delay": 2,           # Base delay (seconds) for exponential backoff
    "quota_retry_delay": 60,       # Retry delay (seconds) when quota is exceeded
    "min_request_interval": 1.0,   # Minimum interval between two requests (seconds)
    "max_request_interval": 10.0,  # Maximum delay for a single request (seconds)
    "exponential_backoff": True,   # Whether to enable exponential backoff
    "jitter": True,                # Whether to add random jitter
}

# CONSERVATIVE_RETRY_CONFIG: Conservative retry strategy, suitable for tight quota or need to reduce request frequency
CONSERVATIVE_RETRY_CONFIG = {
    "llm_max_retries": 3,           # Fewer maximum retry attempts
    "llm_base_delay": 5,           # Longer base delay
    "quota_retry_delay": 120,      # Wait longer when quota is exceeded
    "min_request_interval": 2.0,   # Longer request interval
    "max_request_interval": 15.0,  # Longer maximum delay
    "exponential_backoff": True,   # Enable exponential backoff
    "jitter": True,                # Enable jitter
}

# AGGRESSIVE_RETRY_CONFIG: Aggressive retry strategy, suitable for high response speed requirements and tolerable higher failure rate
AGGRESSIVE_RETRY_CONFIG = {
    "llm_max_retries": 8,           # More maximum retry attempts
    "llm_base_delay": 1,           # Shorter base delay
    "quota_retry_delay": 30,       # Shorter wait when quota is exceeded
    "min_request_interval": 0.5,   # Shorter request interval
    "max_request_interval": 5.0,   # Shorter maximum delay
    "exponential_backoff": True,   # Enable exponential backoff
    "jitter": True,                # Enable jitter
}

# QUOTA_EXCEEDED_CONFIG: Retry strategy specifically for quota exceeded scenarios
QUOTA_EXCEEDED_CONFIG = {
    "llm_max_retries": 2,           # Very few maximum retry attempts
    "llm_base_delay": 10,          # Longer base delay
    "quota_retry_delay": 300,      # Wait 5 minutes when quota is exceeded
    "min_request_interval": 5.0,   # Longest request interval
    "max_request_interval": 30.0,  # Longest maximum delay
    "exponential_backoff": True,   # Enable exponential backoff
    "jitter": True,                # Enable jitter
}

# Mapping from configuration name to specific configuration
CONFIG_MAP = {
    "default": DEFAULT_RETRY_CONFIG,           # Default configuration
    "conservative": CONSERVATIVE_RETRY_CONFIG, # Conservative configuration
    "aggressive": AGGRESSIVE_RETRY_CONFIG,     # Aggressive configuration
    "quota_exceeded": QUOTA_EXCEEDED_CONFIG,   # Quota exceeded specific configuration
}


class QuotaRetryManager:
    """Quota Retry Manager"""
    
    def __init__(self, config_name: str = "default"):
        """
        Initialize retry manager
        
        Args:
            config_name: Configuration name ("default", "conservative", "aggressive", "quota_exceeded")
        """
        self.config = CONFIG_MAP.get(config_name, DEFAULT_RETRY_CONFIG).copy()
        self.last_request_time = 0
        self.request_count = 0
        self.quota_exceeded_count = 0
    
    def is_quota_exceeded_error(self, error_message: str) -> bool:
        """
        Check if it is a quota exceeded error
        
        Args:
            error_message: Error message
            
        Returns:
            bool: Whether it is a quota exceeded error
        """
        quota_indicators = [
            "429",
            "quota",
            "rate limit",
            "exceeded your current quota",
            "GenerateRequestsPerDayPerProjectPerModel"
        ]
        return any(indicator.lower() in error_message.lower() for indicator in quota_indicators)
    
    def extract_retry_delay(self, error_message: str) -> int:
        """
        Extract retry delay time from error message
        
        Args:
            error_message: Error message
            
        Returns:
            int: Retry delay time (seconds)
        """
        try:
            if "retry_delay" in error_message:
                match = re.search(r'retry_delay\s*{\s*seconds:\s*(\d+)', error_message)
                if match:
                    return int(match.group(1))
        except Exception as e:
            logger.error(f"Failed to extract retry delay: {e}")
        
        return self.config["quota_retry_delay"]
    
    def calculate_backoff_delay(self, attempt: int) -> float:
        """
        Calculate exponential backoff delay
        
        Args:
            attempt: Current attempt number
            
        Returns:
            float: Delay time (seconds)
        """
        base_delay = self.config["llm_base_delay"]
        
        if self.config["exponential_backoff"]:
            delay = base_delay * (2 ** attempt)
        else:
            delay = base_delay * (attempt + 1)
        
        # Add random jitter
        if self.config["jitter"]:
            jitter = random.uniform(0, 1)
            delay += jitter
        
        # Limit maximum delay
        max_delay = self.config["max_request_interval"]
        return min(delay, max_delay)
    
    def wait_for_rate_limit(self):
        """Wait for request interval limit"""
        current_time = time.time()
        time_since_last = current_time - self.last_request_time
        min_interval = self.config["min_request_interval"]
        
        if time_since_last < min_interval:
            sleep_time = min_interval - time_since_last
            time.sleep(sleep_time)
        
        self.last_request_time = time.time()
        self.request_count += 1
    
    def call_with_retry(self, llm_instance, messages: List[HumanMessage], 
                       operation_name: str = "LLM call") -> Optional[Any]:
        """
        LLM call with retry mechanism
        
        Args:
            llm_instance: LLM instance
            messages: List of messages
            operation_name: Operation name (for logging)
            
        Returns:
            Optional[Any]: LLM response or None (if all retries fail)
        """
        max_retries = self.config["llm_max_retries"]
        
        for attempt in range(max_retries):
            try:
                # Wait for request interval
                self.wait_for_rate_limit()
                response = llm_instance.invoke(messages)
                # 针对Qwen模型自动去除<think>...</think>内容
                model_name = getattr(llm_instance, 'model_name', None)
                if model_name and ("Qwen" in model_name or "Qwen3-32B" in model_name):
                    content = getattr(response, 'content', None)
                    if isinstance(content, str):
                        cleaned = re.sub(r"<think>.*?</think>", "", content, flags=re.DOTALL)
                        response.content = cleaned
                return response
                
            except Exception as e:
                error_message = str(e)
                # Check if it is a quota exceeded error
                if self.is_quota_exceeded_error(error_message):
                    self.quota_exceeded_count += 1
                    retry_delay = self.extract_retry_delay(error_message)
                    min_delay = 1
                    if retry_delay < min_delay:
                        random_retry_delay = retry_delay
                    else:
                        random_retry_delay = random.randint(min_delay, retry_delay)
                    logger.error(f"API quota exceeded - waiting {random_retry_delay} seconds before retrying...")
                    time.sleep(random_retry_delay)
                else:
                    # Other errors use exponential backoff
                    delay = self.calculate_backoff_delay(attempt)
                    time.sleep(delay)
                # Last attempt failed
                if attempt == max_retries - 1:
                    logger.error(f"{operation_name} - All {max_retries} attempts failed: {error_message}")
                    raise e
        return None
    
    def get_stats(self) -> Dict[str, Any]:
        """
        Get retry statistics
        
        Returns:
            Dict[str, Any]: Statistics
        """
        return {
            "request_count": self.request_count,
            "quota_exceeded_count": self.quota_exceeded_count,
            "config": self.config,
            "last_request_time": self.last_request_time
        }
    
    def reset_stats(self):
        """Reset statistics"""
        self.request_count = 0
        self.quota_exceeded_count = 0

class QuotaAwareWorkflow:
    """Workflow base class integrated with quota retry"""
    
    def __init__(self, language: str = "English", retry_config: str = "default"):
        """
        Initialize workflow
        
        Args:
            language: Target language
            retry_config: Retry configuration name
        """
        self.language = language
        self.retry_manager = QuotaRetryManager(retry_config)
        # These properties will be set in subclasses
        # 使用配置的OpenAI作为主要LLM提供商
        base_url = os.getenv("OPENAI_BASE_URL")
        api_key = os.getenv("OPENAI_API_KEY") 
        model = os.getenv("OPENAI_MODEL") or "gpt-4o-mini"
        
        if api_key and base_url:
            self.llm = ChatOpenAI(
                model=model,
                temperature=0.3,
                base_url=base_url,
                api_key=SecretStr(api_key),
            )
            logger.info(f"使用OpenAI LLM: {model} at {base_url}")
        else:
            # 备选：使用Google Generative AI
            google_api_key = os.getenv("GOOGLE_API_KEY")
            if google_api_key:
                self.llm = ChatGoogleGenerativeAI(
                    model="gemini-2.0-flash-exp", 
                    temperature=0.3,
                    api_key=SecretStr(google_api_key)
                )
                logger.info("使用Google Generative AI: gemini-2.0-flash-exp")
            else:
                raise ValueError("请配置OPENAI_API_KEY和OPENAI_BASE_URL或GOOGLE_API_KEY")
        self.http_timeout = 30
        self.max_retries = 3
        self.top_news_count = 5
        # 文案英文单词数量上限（默认 250，可通过环境变量 MAX_WORDS_LIMIT 配置）
        try:
            self.max_words = int(os.getenv("MAX_WORDS_LIMIT", "250"))
        except Exception:
            self.max_words = 250
        # 新闻时效天数配置（可通过环境变量 NEWS_FRESHNESS_DAYS 配置，默认 10 天）
        try:
            self.freshness_days = int(os.getenv("NEWS_FRESHNESS_DAYS", "10"))
        except Exception:
            self.freshness_days = 10
    
    def safe_llm_call(self, messages: List[HumanMessage], 
                      operation_name: str = "LLM call") -> Optional[Any]:
        """
        Safe LLM call (with retry)
        
        Args:
            messages: List of messages
            operation_name: Operation name
            
        Returns:
            Optional[Any]: LLM response or None
        """
        if not self.llm:
            raise ValueError("LLM instance not initialized")
        return self.retry_manager.call_with_retry(
            self.llm, 
            messages, 
            operation_name
        )
    
    def get_retry_stats(self) -> Dict[str, Any]:
        """
        Get retry statistics
        
        Returns:
            Dict[str, Any]: Statistics
        """
        return self.retry_manager.get_stats()
    
    def reset_retry_stats(self):
        """Reset retry statistics"""
        self.retry_manager.reset_stats()