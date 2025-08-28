"""
新闻分析节点
使用LLM分析新闻内容，生成摘要、关键话题和情感分析
"""

from typing import Dict, Any, List, Tuple
from langchain_core.messages import HumanMessage

from .base_node import BaseDigitalHumanNode
from core.prompt.prompt_template import get_news_summary_prompt
from core.utils.utils import safe_json_parse


class NewsAnalyzer(BaseDigitalHumanNode):
    """新闻分析节点"""
    
    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "rss_data": ("RSS_DATA", {}),
                "llm_provider": ("LLM_PROVIDER", {}),
            }
        }
    
    RETURN_TYPES = ("NEWS_ANALYSIS",)
    RETURN_NAMES = ("analysis",)
    
    def process(self, rss_data: Dict[str, Any], llm_provider: Any) -> Tuple[Dict[str, Any]]:
        """处理新闻分析"""
        
        self.log_process_start("News Analyzer", {"rss_data_keys": list(rss_data.keys())})
        
        try:
            # 验证输入数据
            if not self.validate_required_inputs(rss_data, ["news_list", "source_name", "success"]):
                return ({"error": "Invalid RSS data", "success": False},)
            
            if not rss_data.get("success", False):
                return ({"error": "RSS data contains errors", "success": False},)
            
            news_list = rss_data.get("news_list", [])
            source_name = rss_data.get("source_name", "")
            
            if not news_list:
                return ({"error": "No news to analyze", "success": False},)
            
            # 生成分析提示词
            analysis_prompt = get_news_summary_prompt(source_name, news_list)
            
            # 调用LLM进行分析
            response = llm_provider.safe_llm_call(
                [HumanMessage(content=analysis_prompt)],
                "News analysis"
            )
            
            if response is None:
                return ({"error": "LLM call failed", "success": False},)
            
            # 解析LLM响应
            result = safe_json_parse(str(response.content))
            if not result:
                return ({"error": "Invalid LLM response format", "success": False},)
            
            # 构建分析结果
            analysis_result = {
                "source_name": source_name,
                "news_summary": result.get("summary", ""),
                "key_topics": result.get("key_topics", []),
                "sentiment_analysis": result.get("sentiment", "neutral"),
                "news_count": len(news_list),
                "success": True,
                "analyzed_at": rss_data.get("processed_at", ""),
                "raw_analysis": result  # 保存原始分析结果
            }
            
            self.log_process_end("News Analyzer", True)
            return (analysis_result,)
            
        except Exception as e:
            error_result = self.handle_error(e, "新闻分析失败")
            return (error_result,)
    
    def _validate_analysis_result(self, result: Dict[str, Any]) -> bool:
        """验证分析结果的完整性"""
        required_fields = ["summary", "key_topics", "sentiment"]
        for field in required_fields:
            if field not in result:
                self.logger.warning(f"分析结果缺少字段: {field}")
                return False
        return True
    
    def _extract_key_insights(self, analysis: Dict[str, Any]) -> Dict[str, Any]:
        """提取关键洞察信息"""
        insights = {
            "topic_count": len(analysis.get("key_topics", [])),
            "sentiment_score": self._convert_sentiment_to_score(analysis.get("sentiment", "neutral")),
            "summary_length": len(analysis.get("summary", "")),
        }
        return insights
    
    def _convert_sentiment_to_score(self, sentiment: str) -> float:
        """将情感分析转换为数值分数"""
        sentiment_map = {
            "positive": 0.7,
            "negative": -0.7,
            "neutral": 0.0,
            "mixed": 0.0
        }
        return sentiment_map.get(sentiment.lower(), 0.0)