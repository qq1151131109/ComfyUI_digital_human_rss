"""
输出格式化节点
将处理后的脚本格式化为最终输出，包含完整的元数据和统计信息
"""

import json
from datetime import datetime
from typing import Dict, Any, Tuple, Optional

from .base_node import BaseDigitalHumanNode


class OutputFormatter(BaseDigitalHumanNode):
    """输出格式化节点"""
    
    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "polished_script": ("POLISHED_SCRIPT", {}),
            },
            "optional": {
                "rss_data": ("RSS_DATA", {}),
                "news_analysis": ("NEWS_ANALYSIS", {}),
                "include_metadata": ("BOOLEAN", {
                    "default": True,
                    "label_on": "包含元数据",
                    "label_off": "仅输出脚本"
                }),
                "output_format": (["json", "text", "structured"], {
                    "default": "structured",
                    "tooltip": "输出格式类型"
                }),
                "include_statistics": ("BOOLEAN", {
                    "default": True,
                    "label_on": "包含统计",
                    "label_off": "不包含统计"
                })
            }
        }
    
    RETURN_TYPES = ("FINAL_OUTPUT", "STRING")
    RETURN_NAMES = ("final_output", "formatted_text")
    
    def process(self, polished_script: Dict[str, Any], 
                rss_data: Optional[Dict[str, Any]] = None,
                news_analysis: Optional[Dict[str, Any]] = None,
                include_metadata: bool = True, output_format: str = "structured",
                include_statistics: bool = True) -> Tuple[Dict[str, Any], str]:
        """处理输出格式化"""
        
        self.log_process_start("Output Formatter", {
            "include_metadata": include_metadata,
            "output_format": output_format,
            "include_statistics": include_statistics,
            "has_rss_data": rss_data is not None,
            "has_analysis": news_analysis is not None
        })
        
        try:
            # 验证输入数据
            if not polished_script.get("success", False):
                error_msg = "Polished script contains errors"
                return ({"error": error_msg, "success": False}, error_msg)
            
            script_text = polished_script.get("full_broadcast_text", "")
            if not script_text or not script_text.strip():
                error_msg = "No script text to format"
                return ({"error": error_msg, "success": False}, error_msg)
            
            # 构建基础输出结构
            final_output = self._build_base_output(polished_script)
            
            # 添加元数据（如果需要）
            if include_metadata:
                final_output["metadata"] = self._build_metadata(
                    polished_script, rss_data, news_analysis
                )
            
            # 添加统计信息（如果需要）
            if include_statistics:
                final_output["statistics"] = self._build_statistics(
                    polished_script, rss_data, news_analysis
                )
            
            # 生成格式化文本
            formatted_text = self._format_output_text(
                final_output, output_format
            )
            
            # 添加处理完成标记
            final_output["processing_completed"] = True
            final_output["final_processing_time"] = datetime.now().isoformat()
            
            self.log_process_end("Output Formatter", True)
            return (final_output, formatted_text)
            
        except Exception as e:
            error_result = self.handle_error(e, "输出格式化失败")
            error_text = f"格式化错误: {str(e)}"
            return (error_result, error_text)
    
    def _build_base_output(self, polished_script: Dict[str, Any]) -> Dict[str, Any]:
        """构建基础输出结构"""
        
        base_output = {
            "broadcast_title": polished_script.get("broadcast_title", "News Broadcast"),
            "full_broadcast_text": polished_script.get("full_broadcast_text", ""),
            "broadcast_duration": polished_script.get("broadcast_duration", "Unknown"),
            "tone_style": polished_script.get("tone_style", "Professional"),
            "target_audience": polished_script.get("target_audience", "General Public"),
            "generated_at": polished_script.get("generated_at", datetime.now().isoformat()),
            "target_language": polished_script.get("target_language", "English"),
            "success": True
        }
        
        return base_output
    
    def _build_metadata(self, polished_script: Dict[str, Any],
                       rss_data: Optional[Dict[str, Any]] = None,
                       news_analysis: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """构建元数据"""
        
        metadata = {
            "workflow_version": "ComfyUI-1.0",
            "processing_pipeline": [
                "RSS Feed Loading",
                "News Analysis", 
                "Script Generation",
                "Translation",
                "Content Polishing",
                "Output Formatting"
            ],
            "generated_timestamp": datetime.now().isoformat()
        }
        
        # 添加RSS源信息
        if rss_data:
            metadata.update({
                "source_name": rss_data.get("source_name", "Unknown"),
                "rss_url": rss_data.get("rss_url", ""),
                "news_count": rss_data.get("total_count", 0),
                "rss_processed_at": rss_data.get("processed_at", "")
            })
        
        # 添加分析信息
        if news_analysis:
            metadata.update({
                "analysis_sentiment": news_analysis.get("sentiment_analysis", "neutral"),
                "key_topics_count": len(news_analysis.get("key_topics", [])),
                "analyzed_at": news_analysis.get("analyzed_at", "")
            })
        
        # 添加翻译和润色信息
        if "translation_metadata" in polished_script:
            metadata["translation"] = polished_script["translation_metadata"]
        
        if "polish_metadata" in polished_script:
            metadata["polishing"] = polished_script["polish_metadata"]
        
        return metadata
    
    def _build_statistics(self, polished_script: Dict[str, Any],
                         rss_data: Optional[Dict[str, Any]] = None,
                         news_analysis: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """构建统计信息"""
        
        script_text = polished_script.get("full_broadcast_text", "")
        
        statistics = {
            "text_length": {
                "characters": len(script_text),
                "words": len(script_text.split()),
                "lines": script_text.count('\n') + 1,
                "paragraphs": len([p for p in script_text.split('\n\n') if p.strip()])
            },
            "estimated_reading_time": self._estimate_reading_time(script_text),
            "processing_stages_completed": 6
        }
        
        # 添加润色统计
        if "polish_stats" in polished_script:
            statistics["polishing"] = polished_script["polish_stats"]
        
        # 添加翻译统计  
        if "translation_metadata" in polished_script:
            trans_meta = polished_script["translation_metadata"]
            statistics["translation"] = {
                "original_length": trans_meta.get("original_length", 0),
                "translated_length": trans_meta.get("translated_length", 0),
                "compression_ratio": (trans_meta.get("translated_length", 0) / 
                                    max(trans_meta.get("original_length", 1), 1))
            }
        
        # 添加新闻源统计
        if rss_data:
            statistics["source"] = {
                "news_articles_processed": rss_data.get("total_count", 0),
                "source_freshness": "recent"  # 可以根据时间戳计算
            }
        
        return statistics
    
    def _format_output_text(self, output: Dict[str, Any], format_type: str) -> str:
        """格式化输出文本"""
        
        if format_type == "json":
            return json.dumps(output, ensure_ascii=False, indent=2)
        
        elif format_type == "text":
            return output.get("full_broadcast_text", "")
        
        elif format_type == "structured":
            return self._format_structured_output(output)
        
        else:
            return str(output)
    
    def _format_structured_output(self, output: Dict[str, Any]) -> str:
        """格式化结构化输出"""
        
        lines = []
        lines.append("=" * 60)
        lines.append(f"📰 {output.get('broadcast_title', 'News Broadcast')}")
        lines.append("=" * 60)
        lines.append("")
        
        # 基本信息
        lines.append("📋 基本信息:")
        lines.append(f"   🕐 生成时间: {output.get('generated_at', 'Unknown')}")
        lines.append(f"   🌍 目标语言: {output.get('target_language', 'Unknown')}")
        lines.append(f"   ⏱️  播报时长: {output.get('broadcast_duration', 'Unknown')}")
        lines.append(f"   🎭 播报风格: {output.get('tone_style', 'Unknown')}")
        lines.append(f"   👥 目标受众: {output.get('target_audience', 'Unknown')}")
        lines.append("")
        
        # 统计信息
        if "statistics" in output:
            stats = output["statistics"]
            lines.append("📊 统计信息:")
            if "text_length" in stats:
                tl = stats["text_length"]
                lines.append(f"   📝 文本长度: {tl.get('characters', 0)} 字符, {tl.get('words', 0)} 词")
                lines.append(f"   📄 段落数量: {tl.get('paragraphs', 0)}")
            
            if "estimated_reading_time" in stats:
                lines.append(f"   ⏰ 预估时长: {stats['estimated_reading_time']}")
            lines.append("")
        
        # 主要内容
        lines.append("📝 播报内容:")
        lines.append("-" * 40)
        lines.append(output.get("full_broadcast_text", ""))
        lines.append("-" * 40)
        lines.append("")
        
        # 元数据
        if "metadata" in output and output["metadata"]:
            lines.append("🔍 处理信息:")
            metadata = output["metadata"]
            if "source_name" in metadata:
                lines.append(f"   📡 新闻源: {metadata['source_name']}")
            if "news_count" in metadata:
                lines.append(f"   📰 新闻数量: {metadata['news_count']}")
            if "workflow_version" in metadata:
                lines.append(f"   🔧 工作流版本: {metadata['workflow_version']}")
        
        lines.append("")
        lines.append("✅ 处理完成")
        lines.append("=" * 60)
        
        return "\n".join(lines)
    
    def _estimate_reading_time(self, text: str) -> str:
        """估算阅读时间"""
        if not text:
            return "0 min"
        
        # 字符数和单词数
        char_count = len(text)
        word_count = len(text.split())
        
        # 估算语速（中文150字/分钟，英文200词/分钟）
        chinese_time = char_count / 150
        english_time = word_count / 200
        
        # 取较大值作为估算
        estimated_minutes = max(chinese_time, english_time)
        
        if estimated_minutes < 1:
            return "< 1 min"
        elif estimated_minutes < 60:
            return f"{int(estimated_minutes)} min"
        else:
            hours = int(estimated_minutes // 60)
            minutes = int(estimated_minutes % 60)
            return f"{hours}h {minutes}min"
    
    def _calculate_quality_score(self, output: Dict[str, Any]) -> float:
        """计算内容质量分数"""
        try:
            score = 1.0
            
            # 基于文本长度的分数
            text = output.get("full_broadcast_text", "")
            if len(text) < 100:
                score *= 0.7  # 过短扣分
            elif len(text) > 2000:
                score *= 0.9  # 过长轻微扣分
            
            # 基于处理步骤完成度的分数
            if "metadata" in output:
                pipeline_steps = output["metadata"].get("processing_pipeline", [])
                completion_ratio = len(pipeline_steps) / 6  # 预期6个步骤
                score *= completion_ratio
            
            # 基于润色效果的分数
            if "statistics" in output and "polishing" in output["statistics"]:
                polish_stats = output["statistics"]["polishing"]
                if polish_stats.get("word_limit_met", True):
                    score *= 1.0
                else:
                    score *= 0.8
            
            return max(0.0, min(1.0, score))
            
        except Exception:
            return 0.5  # 默认分数