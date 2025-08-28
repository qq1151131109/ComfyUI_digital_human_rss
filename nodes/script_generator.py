"""
播报脚本生成节点
基于新闻分析结果和参考脚本生成播报脚本
"""

import json
from datetime import datetime
from typing import Dict, Any, Tuple
from langchain_core.messages import HumanMessage
from pydantic import BaseModel, Field

from .base_node import BaseDigitalHumanNode
from core.prompt.prompt_template import get_broadcast_script_prompt
from core.utils.utils import safe_json_parse


class NewsBroadcastOutput(BaseModel):
    """新闻播报输出模型"""
    broadcast_title: str = Field(description="播报标题")
    full_broadcast_text: str = Field(description="完整播报脚本")
    broadcast_duration: str = Field(description="预计播报时长")
    tone_style: str = Field(description="播报风格和语调")
    target_audience: str = Field(description="目标受众")
    generated_at: str = Field(description="生成时间")


class BroadcastScriptGenerator(BaseDigitalHumanNode):
    """播报脚本生成节点"""
    
    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "rss_data": ("RSS_DATA", {}),
                "news_analysis": ("NEWS_ANALYSIS", {}),
                "reference_script": ("REFERENCE_SCRIPT", {}),
                "llm_provider": ("LLM_PROVIDER", {}),
            },
            "optional": {
                "custom_style": ("STRING", {
                    "default": "",
                    "multiline": True,
                    "placeholder": "可选：自定义播报风格要求"
                }),
            }
        }
    
    RETURN_TYPES = ("BROADCAST_SCRIPT",)
    RETURN_NAMES = ("script",)
    
    def process(self, rss_data: Dict[str, Any], news_analysis: Dict[str, Any], 
                reference_script: Dict[str, Any], llm_provider: Any,
                custom_style: str = "") -> Tuple[Dict[str, Any]]:
        """处理脚本生成"""
        
        self.log_process_start("Broadcast Script Generator", {
            "has_rss_data": bool(rss_data),
            "has_analysis": bool(news_analysis),
            "has_reference": bool(reference_script),
            "custom_style": bool(custom_style.strip())
        })
        
        try:
            # 验证输入数据
            if not self._validate_inputs(rss_data, news_analysis, reference_script):
                return ({"error": "Invalid input data", "success": False},)
            
            # 提取数据
            source_name = rss_data.get("source_name", "")
            news_list = rss_data.get("news_list", [])
            news_summary = news_analysis.get("news_summary", "")
            key_topics = news_analysis.get("key_topics", [])
            sentiment = news_analysis.get("sentiment_analysis", "neutral")
            reference_text = reference_script.get("content", "")
            
            # 生成脚本生成提示词
            script_prompt = get_broadcast_script_prompt(
                source_name=source_name,
                news_summary=news_summary,
                key_topics=key_topics,
                sentiment=sentiment,
                news_data=json.dumps(news_list[:10], ensure_ascii=False, indent=2),
                now_iso=datetime.now().isoformat(),
                reference_script=reference_text
            )
            
            # 如果有自定义风格要求，添加到提示词中
            if custom_style.strip():
                script_prompt += f"\n\n附加风格要求: {custom_style}"
            
            # 调用LLM生成脚本
            response = llm_provider.safe_llm_call(
                [HumanMessage(content=script_prompt)],
                "Broadcast script generation"
            )
            
            if response is None:
                return ({"error": "LLM call failed for script generation", "success": False},)
            
            # 解析LLM响应
            result = safe_json_parse(str(response.content))
            if not result:
                return ({"error": "Invalid LLM response format", "success": False},)
            
            # 验证并构建脚本输出
            try:
                # 处理metadata字段（如果是字符串需要转换）
                if isinstance(result.get("metadata"), str):
                    try:
                        result["metadata"] = json.loads(result["metadata"])
                    except Exception as e:
                        self.logger.warning(f"无法解析metadata字段: {e}")
                        result["metadata"] = {}
                
                # 使用Pydantic验证输出格式
                broadcast_output = NewsBroadcastOutput(**result)
                
                # 构建最终结果
                script_result = {
                    **broadcast_output.model_dump(),
                    "source_name": source_name,
                    "news_count": len(news_list),
                    "reference_style": reference_script.get("style", "default"),
                    "generation_metadata": {
                        "key_topics_count": len(key_topics),
                        "sentiment": sentiment,
                        "has_custom_style": bool(custom_style.strip()),
                        "generation_timestamp": datetime.now().isoformat()
                    },
                    "success": True
                }
                
                self.log_process_end("Broadcast Script Generator", True)
                return (script_result,)
                
            except Exception as e:
                self.logger.error(f"脚本输出格式验证失败: {e}")
                return ({"error": f"Script format validation failed: {str(e)}", "success": False},)
            
        except Exception as e:
            error_result = self.handle_error(e, "播报脚本生成失败")
            return (error_result,)
    
    def _validate_inputs(self, rss_data: Dict[str, Any], news_analysis: Dict[str, Any], 
                        reference_script: Dict[str, Any]) -> bool:
        """验证输入数据的完整性"""
        
        # 验证RSS数据
        if not rss_data.get("success", False):
            self.logger.error("RSS数据包含错误")
            return False
        
        if not rss_data.get("news_list"):
            self.logger.error("RSS数据中没有新闻列表")
            return False
        
        # 验证新闻分析
        if not news_analysis.get("success", False):
            self.logger.error("新闻分析数据包含错误")
            return False
        
        required_analysis_fields = ["news_summary", "key_topics", "sentiment_analysis"]
        for field in required_analysis_fields:
            if field not in news_analysis:
                self.logger.error(f"新闻分析缺少必需字段: {field}")
                return False
        
        # 验证参考脚本
        if not reference_script.get("content"):
            self.logger.error("参考脚本内容为空")
            return False
        
        return True
    
    def _estimate_reading_time(self, text: str) -> str:
        """估算播报时长"""
        if not text:
            return "0 min"
        
        # 假设平均语速：中文150字/分钟，英文200词/分钟
        char_count = len(text)
        word_count = len(text.split())
        
        # 简单估算（取较大值）
        chinese_time = char_count / 150
        english_time = word_count / 200
        
        estimated_minutes = max(chinese_time, english_time)
        
        if estimated_minutes < 1:
            return "< 1 min"
        elif estimated_minutes < 60:
            return f"{int(estimated_minutes)} min"
        else:
            hours = int(estimated_minutes // 60)
            minutes = int(estimated_minutes % 60)
            return f"{hours}h {minutes}min"