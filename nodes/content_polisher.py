"""
内容润色节点
对翻译后的脚本进行润色，包括语言优化和字数控制
"""

import re
from typing import Dict, Any, Tuple, Optional
from langchain_core.messages import HumanMessage

from .base_node import BaseDigitalHumanNode


class ContentPolisher(BaseDigitalHumanNode):
    """内容润色节点"""
    
    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "translated_script": ("TRANSLATED_SCRIPT", {}),
                "llm_provider": ("LLM_PROVIDER", {}),
            },
            "optional": {
                "max_words": ("INT", {
                    "default": 250,
                    "min": 50,
                    "max": 1000,
                    "step": 10,
                    "tooltip": "英文单词数限制（仅对英文生效）"
                }),
                "polish_level": (["light", "medium", "heavy"], {
                    "default": "medium",
                    "tooltip": "润色强度"
                }),
                "max_polish_attempts": ("INT", {
                    "default": 3,
                    "min": 1,
                    "max": 5,
                    "step": 1
                }),
                "preserve_structure": ("BOOLEAN", {
                    "default": True,
                    "label_on": "保持结构",
                    "label_off": "允许重构"
                })
            }
        }
    
    RETURN_TYPES = ("POLISHED_SCRIPT",)
    RETURN_NAMES = ("polished_script",)
    
    def process(self, translated_script: Dict[str, Any], llm_provider: Any,
                max_words: int = 250, polish_level: str = "medium",
                max_polish_attempts: int = 3, preserve_structure: bool = True) -> Tuple[Dict[str, Any]]:
        """处理内容润色"""
        
        self.log_process_start("Content Polisher", {
            "max_words": max_words,
            "polish_level": polish_level,
            "max_attempts": max_polish_attempts,
            "preserve_structure": preserve_structure
        })
        
        try:
            # 验证输入数据
            if not translated_script.get("success", False):
                return ({"error": "Translated script contains errors", "success": False},)
            
            original_text = translated_script.get("full_broadcast_text", "")
            if not original_text or not original_text.strip():
                return ({"error": "No script text to polish", "success": False},)
            
            target_language = translated_script.get("target_language", "English")
            
            # 检查是否需要字数限制（仅对英文）
            has_word_limit = target_language.lower().startswith("english")
            effective_max_words = max_words if has_word_limit else None
            
            # 执行润色处理
            polished_text = self._polish_text(
                original_text, target_language, llm_provider,
                polish_level, effective_max_words, max_polish_attempts,
                preserve_structure
            )
            
            if not polished_text:
                self.logger.warning("润色失败，返回原始文本")
                polished_text = original_text
            
            # 统计和验证
            word_count = self._count_english_words(polished_text) if has_word_limit else 0
            char_count = len(polished_text)
            
            polish_stats = {
                "original_length": len(original_text),
                "polished_length": char_count,
                "word_count": word_count,
                "compression_ratio": round(char_count / len(original_text), 3) if len(original_text) > 0 else 1.0,
                "word_limit_met": not has_word_limit or word_count <= max_words,
                "polish_level": polish_level,
                "attempts_used": max_polish_attempts
            }
            
            # 构建润色结果
            result = {
                **translated_script,
                "full_broadcast_text": polished_text,
                "polish_stats": polish_stats,
                "content_polished": True,
                "polish_metadata": {
                    "target_language": target_language,
                    "had_word_limit": has_word_limit,
                    "max_words_setting": max_words,
                    "preserve_structure": preserve_structure
                }
            }
            
            # 记录润色结果
            if has_word_limit:
                if word_count <= max_words:
                    self.logger.info(f"润色成功，单词数: {word_count}/{max_words}")
                else:
                    self.logger.warning(f"润色后仍超过单词限制: {word_count}/{max_words}")
            else:
                self.logger.info(f"润色完成，字符数: {char_count} (无单词限制)")
            
            self.log_process_end("Content Polisher", True)
            return (result,)
            
        except Exception as e:
            error_result = self.handle_error(e, "内容润色失败")
            return (error_result,)
    
    def _polish_text(self, text: str, language: str, llm_provider: Any,
                    polish_level: str, max_words: Optional[int], max_attempts: int,
                    preserve_structure: bool) -> str:
        """执行文本润色"""
        
        current_text = text
        
        for attempt in range(max_attempts):
            try:
                # 构建润色提示词
                polish_prompt = self._build_polish_prompt(
                    current_text, language, polish_level, max_words, preserve_structure
                )
                
                response = llm_provider.safe_llm_call(
                    [HumanMessage(content=polish_prompt)],
                    f"Content polishing attempt {attempt + 1}"
                )
                
                if response is None:
                    self.logger.warning(f"润色尝试 {attempt + 1} LLM调用失败")
                    continue
                
                polished = str(response.content).strip()
                
                if not polished or polished == current_text:
                    self.logger.warning(f"润色尝试 {attempt + 1} 无效果")
                    continue
                
                # 验证润色结果
                if self._validate_polished_text(polished, language, max_words):
                    self.logger.info(f"润色成功 (尝试 {attempt + 1}/{max_attempts})")
                    return polished
                else:
                    self.logger.warning(f"润色结果验证失败 (尝试 {attempt + 1}/{max_attempts})")
                    current_text = polished  # 继续使用这个结果进行下一次尝试
                    
            except Exception as e:
                self.logger.error(f"润色尝试 {attempt + 1} 异常: {e}")
        
        # 如果所有尝试都失败，返回最后一次的结果或原始文本
        return current_text if current_text != text else text
    
    def _build_polish_prompt(self, text: str, language: str, polish_level: str,
                           max_words: Optional[int], preserve_structure: bool) -> str:
        """构建润色提示词"""
        
        # 基础指令
        base_instruction = (
            "You are an expert copy editor specializing in news broadcast scripts. "
            "Your task is to polish the following text while maintaining its factual accuracy."
        )
        
        # 润色级别指令
        polish_instructions = {
            "light": (
                "- Make minimal changes to improve readability\n"
                "- Fix obvious grammar and punctuation errors\n"
                "- Ensure smooth sentence flow"
            ),
            "medium": (
                "- Improve sentence structure and readability\n"
                "- Enhance clarity and conciseness\n"
                "- Optimize word choice for broadcast delivery\n"
                "- Fix grammar, punctuation, and style issues"
            ),
            "heavy": (
                "- Significantly improve writing quality and style\n"
                "- Restructure sentences for optimal broadcast delivery\n"
                "- Enhance engagement while maintaining professionalism\n"
                "- Optimize pacing and rhythm for speech"
            )
        }
        
        # 结构保持指令
        structure_instruction = ""
        if preserve_structure:
            structure_instruction = "- Preserve the original logical structure and segment order\n"
        
        # 字数限制指令
        word_limit_instruction = ""
        if max_words:
            word_limit_instruction = (
                f"- CRITICAL: The final text must have at most {max_words} English words\n"
                f"- If necessary, summarize content to meet this limit\n"
                f"- Prioritize the most important information\n"
            )
        
        # 语言特定指令
        language_instruction = self._get_language_specific_polish_instruction(language)
        
        # 组装提示词
        prompt = (
            f"{base_instruction}\n\n"
            f"Polish Level: {polish_level.upper()}\n"
            f"Target Language: {language}\n\n"
            f"Instructions:\n"
            f"{polish_instructions.get(polish_level, polish_instructions['medium'])}\n"
            f"{structure_instruction}"
            f"{word_limit_instruction}"
            f"{language_instruction}\n"
            f"- Output only the polished text, no explanations or metadata\n"
            f"- Maintain all facts, numbers, names, and dates exactly\n\n"
            f"[Text to Polish]\n{text}"
        )
        
        return prompt
    
    def _get_language_specific_polish_instruction(self, language: str) -> str:
        """获取特定语言的润色指令"""
        instructions = {
            "Chinese": "- 确保使用标准中文表达，适合新闻播报\n- 注意句子节奏和停顿\n",
            "English": "- Use clear, broadcast-appropriate English\n- Ensure proper sentence rhythm for speech\n",
            "Japanese": "- Use appropriate formal Japanese expressions\n- Maintain proper keigo (honorific) usage\n",
            "German": "- Use clear, standard High German\n- Avoid overly complex compound words\n",
            "French": "- Use standard French suitable for broadcasting\n- Ensure proper liaison and pronunciation flow\n",
        }
        return instructions.get(language, "- Use clear, professional language suitable for broadcasting\n")
    
    def _validate_polished_text(self, text: str, language: str, max_words: Optional[int]) -> bool:
        """验证润色结果"""
        if not text or not text.strip():
            return False
        
        # 检查英文字数限制
        if max_words and language.lower().startswith("english"):
            word_count = self._count_english_words(text)
            if word_count > max_words:
                return False
        
        return True
    
    def _count_english_words(self, text: str) -> int:
        """统计英文单词数"""
        if not isinstance(text, str) or not text:
            return 0
        
        # 使用正则表达式匹配英文单词（包括缩写）
        tokens = re.findall(r"[A-Za-z]+(?:'[A-Za-z]+)?", text)
        return len(tokens)
    
    def _estimate_improvement_score(self, original: str, polished: str) -> float:
        """估算润色改进分数"""
        try:
            # 简单的改进度量：基于长度变化和结构复杂度
            original_len = len(original)
            polished_len = len(polished)
            
            # 计算压缩比（适度压缩通常是好的）
            compression_ratio = polished_len / original_len if original_len > 0 else 1.0
            
            # 理想的压缩比在0.8-1.2之间
            compression_score = 1.0 - abs(compression_ratio - 1.0)
            
            # 句子数量变化（过度简化或复杂化都不好）
            original_sentences = original.count('.') + original.count('!') + original.count('?')
            polished_sentences = polished.count('.') + polished.count('!') + polished.count('?')
            
            sentence_ratio = polished_sentences / original_sentences if original_sentences > 0 else 1.0
            sentence_score = 1.0 - abs(sentence_ratio - 1.0) * 0.5
            
            # 综合分数
            improvement_score = (compression_score * 0.6 + sentence_score * 0.4)
            return max(0.0, min(1.0, improvement_score))
            
        except Exception:
            return 0.5  # 默认中等分数