"""
多语言翻译节点
将播报脚本翻译成目标语言，支持13种语言
"""

from typing import Dict, Any, Tuple
from langchain_core.messages import HumanMessage

from .base_node import BaseDigitalHumanNode


class MultiLanguageTranslator(BaseDigitalHumanNode):
    """多语言翻译节点"""
    
    SUPPORTED_LANGUAGES = [
        "English", "Chinese", "Japanese", "German", "French", 
        "Spanish", "Korean", "Arabic", "Russian", "Dutch", 
        "Italian", "Polish", "Portuguese"
    ]
    
    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "broadcast_script": ("BROADCAST_SCRIPT", {}),
                "llm_provider": ("LLM_PROVIDER", {}),
                "target_language": (cls.SUPPORTED_LANGUAGES, {
                    "default": "English"
                }),
            },
            "optional": {
                "max_translation_attempts": ("INT", {
                    "default": 3,
                    "min": 1,
                    "max": 5,
                    "step": 1
                }),
                "preserve_format": ("BOOLEAN", {
                    "default": True,
                    "label_on": "保持格式",
                    "label_off": "不保持格式"
                })
            }
        }
    
    RETURN_TYPES = ("TRANSLATED_SCRIPT",)
    RETURN_NAMES = ("translated_script",)
    
    def process(self, broadcast_script: Dict[str, Any], llm_provider: Any, 
                target_language: str, max_translation_attempts: int = 3,
                preserve_format: bool = True) -> Tuple[Dict[str, Any]]:
        """处理多语言翻译"""
        
        self.log_process_start("Multi-Language Translator", {
            "target_language": target_language,
            "max_attempts": max_translation_attempts,
            "preserve_format": preserve_format
        })
        
        try:
            # 验证输入数据
            if not broadcast_script.get("success", False):
                return ({"error": "Broadcast script contains errors", "success": False},)
            
            script_text = broadcast_script.get("full_broadcast_text", "")
            if not script_text or not script_text.strip():
                return ({"error": "No script text to translate", "success": False},)
            
            # 检测当前语言
            current_language = self._detect_language(script_text, llm_provider)
            
            # 如果已经是目标语言，跳过翻译
            if current_language.lower() == target_language.lower():
                self.logger.info(f"脚本已经是目标语言 ({target_language})，跳过翻译")
                result = {
                    **broadcast_script,
                    "target_language": target_language,
                    "translation_skipped": True,
                    "translation_reason": "Already in target language"
                }
                self.log_process_end("Multi-Language Translator", True)
                return (result,)
            
            # 执行翻译
            translated_text = self._translate_text(
                script_text, target_language, llm_provider, 
                max_translation_attempts, preserve_format
            )
            
            if not translated_text:
                return ({"error": "Translation failed", "success": False},)
            
            # 验证翻译结果
            is_valid = self._validate_translation(
                translated_text, target_language, llm_provider
            )
            
            if not is_valid:
                self.logger.warning("翻译结果语言验证失败，但仍返回结果")
            
            # 构建翻译结果
            result = {
                **broadcast_script,
                "full_broadcast_text": translated_text,
                "target_language": target_language,
                "original_language": current_language,
                "translation_validated": is_valid,
                "translation_metadata": {
                    "attempts_used": max_translation_attempts,
                    "preserve_format": preserve_format,
                    "original_length": len(script_text),
                    "translated_length": len(translated_text)
                }
            }
            
            self.log_process_end("Multi-Language Translator", True)
            return (result,)
            
        except Exception as e:
            error_result = self.handle_error(e, "多语言翻译失败")
            return (error_result,)
    
    def _detect_language(self, text: str, llm_provider: Any) -> str:
        """检测文本语言"""
        try:
            prompt = (
                f"Please identify the primary language of the following text. "
                f"Respond with only the language name in English (e.g., 'English', 'Chinese', 'Spanish').\n\n"
                f"Text: {text[:500]}..."  # 只用前500字符检测
            )
            
            response = llm_provider.safe_llm_call(
                [HumanMessage(content=prompt)],
                "Language detection"
            )
            
            if response:
                detected_lang = str(response.content).strip()
                self.logger.info(f"检测到语言: {detected_lang}")
                return detected_lang
            else:
                self.logger.warning("语言检测失败，假设为英文")
                return "English"
                
        except Exception as e:
            self.logger.error(f"语言检测异常: {e}")
            return "English"
    
    def _translate_text(self, text: str, target_language: str, llm_provider: Any, 
                       max_attempts: int, preserve_format: bool) -> str:
        """翻译文本"""
        
        format_instruction = ""
        if preserve_format:
            format_instruction = (
                "IMPORTANT: Preserve the original formatting, structure, and any special "
                "characters or markup. Maintain paragraph breaks, bullet points, and text layout."
            )
        
        for attempt in range(max_attempts):
            try:
                prompt = (
                    f"Please translate the following text into {target_language}, "
                    f"keeping the original meaning, style, and tone.\n"
                    f"{format_instruction}\n"
                    f"Output only the translated text, no explanations or comments.\n\n"
                    f"[Text to translate]\n{text}"
                )
                
                response = llm_provider.safe_llm_call(
                    [HumanMessage(content=prompt)],
                    f"Translation attempt {attempt + 1}"
                )
                
                if response is None:
                    continue
                
                translated = str(response.content).strip()
                
                # 简单验证：翻译结果不应该为空或与原文完全相同
                if translated and translated != text:
                    self.logger.info(f"翻译成功 (尝试 {attempt + 1}/{max_attempts})")
                    return translated
                else:
                    self.logger.warning(f"翻译结果无效 (尝试 {attempt + 1}/{max_attempts})")
                    
            except Exception as e:
                self.logger.error(f"翻译尝试 {attempt + 1} 失败: {e}")
        
        self.logger.error(f"所有翻译尝试都失败了 ({max_attempts} 次)")
        return ""
    
    def _validate_translation(self, translated_text: str, target_language: str, 
                            llm_provider: Any) -> bool:
        """验证翻译结果的语言正确性"""
        try:
            prompt = (
                f"Please determine whether the following text is in {target_language}. "
                f"Answer only 'Yes' or 'No':\n\n{translated_text[:300]}..."  # 只验证前300字符
            )
            
            response = llm_provider.safe_llm_call(
                [HumanMessage(content=prompt)],
                "Translation validation"
            )
            
            if response:
                answer = str(response.content).strip().lower()
                is_valid = answer == "yes"
                self.logger.info(f"翻译验证结果: {answer} ({'通过' if is_valid else '未通过'})")
                return is_valid
            else:
                self.logger.warning("翻译验证失败")
                return False
                
        except Exception as e:
            self.logger.error(f"翻译验证异常: {e}")
            return False
    
    def _get_language_specific_instructions(self, language: str) -> str:
        """获取特定语言的翻译指导"""
        instructions = {
            "Chinese": "请确保使用标准中文（简体），保持自然流畅的表达。",
            "Japanese": "Please use polite Japanese expressions (敬語) appropriate for news broadcasting.",
            "Arabic": "Please use Modern Standard Arabic suitable for news broadcasting.",
            "Korean": "Please use formal Korean expressions appropriate for news broadcasting.",
            "German": "Please use standard High German suitable for formal broadcasting.",
            "French": "Please use standard French suitable for formal news broadcasting.",
            "Spanish": "Please use standard Spanish suitable for formal news broadcasting.",
            "Russian": "Please use standard Russian suitable for formal news broadcasting.",
            "Dutch": "Please use standard Dutch suitable for formal news broadcasting.",
            "Italian": "Please use standard Italian suitable for formal news broadcasting.",
            "Polish": "Please use standard Polish suitable for formal news broadcasting.",
            "Portuguese": "Please use standard Portuguese suitable for formal news broadcasting."
        }
        return instructions.get(language, "")