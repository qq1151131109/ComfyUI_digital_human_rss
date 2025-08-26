#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Smart Workflow Integrator
智能工作流整合器 - 整合新的智能选题系统与现有的翻译、润色、验证流程
"""
import json
import uuid
import time
from datetime import datetime
from typing import Dict, List, Optional, Tuple, Any
from dataclasses import dataclass

from langchain_core.messages import HumanMessage
from core.logger.logger_config import get_logger
from core.models.smart_workflow_state import SmartWorkflowState, NewsItem, CreatedContent
from core.models.content_models import ContentQualityAssessment, QualityLevel
from core.workflow.quota_retry_manager import QuotaAwareWorkflow
from core.utils.utils import safe_json_parse
import re

logger = get_logger("smart_workflow_integrator")


@dataclass
class IntegrationConfig:
    """整合配置"""
    max_translation_retries: int = 3
    max_polish_attempts: int = 3
    max_validation_retries: int = 3
    quality_threshold: float = 0.7
    word_limit_english: int = 250
    word_limit_flexibility: float = 0.1  # 10%的弹性


class SmartWorkflowIntegrator(QuotaAwareWorkflow):
    """智能工作流整合器"""
    
    def __init__(self, language: str = "English", retry_config: str = "default", config: Optional[IntegrationConfig] = None):
        """
        初始化整合器
        
        Args:
            language: 目标语言
            retry_config: 重试配置
            config: 整合配置
        """
        super().__init__(language, retry_config)
        self.config = config or IntegrationConfig()
        self.execution_id = str(uuid.uuid4())
        
        logger.info(f"SmartWorkflowIntegrator initialized - Language: {language}, ID: {self.execution_id}")
    
    async def integrate_with_post_processing(self, 
                                           state: SmartWorkflowState,
                                           created_content: CreatedContent,
                                           quality_assessment: ContentQualityAssessment) -> Tuple[Dict[str, Any], bool]:
        """
        将智能创作的内容与现有的后处理流程整合
        
        Args:
            state: 智能工作流状态
            created_content: 创作内容
            quality_assessment: 质量评估
            
        Returns:
            Tuple[Dict[str, Any], bool]: (最终输出, 是否成功)
        """
        start_time = time.time()
        logger.info(f"Starting post-processing integration for content: {created_content.broadcast_title}")
        
        try:
            # Step 1: 准备翻译输入
            translation_state = self._prepare_translation_state(state, created_content)
            
            # Step 2: 执行翻译（如果需要）
            if self.language.lower() != "english":
                logger.info("Step 2: Executing translation")
                translation_state = await self._execute_translation(translation_state)
                
                if translation_state.get("error"):
                    logger.error(f"Translation failed: {translation_state['error']}")
                    return {"error": translation_state["error"]}, False
            
            # Step 3: 执行润色和字数控制
            logger.info("Step 3: Executing polishing and length control")
            translation_state = await self._execute_polishing(translation_state)
            
            # Step 4: 执行语言验证
            logger.info("Step 4: Executing language validation")
            translation_state = await self._execute_language_validation(translation_state)
            
            # Step 5: 格式化最终输出
            logger.info("Step 5: Formatting final output")
            final_output = await self._format_integrated_output(
                translation_state, created_content, quality_assessment, state
            )
            
            integration_time = time.time() - start_time
            logger.info(f"Post-processing integration completed in {integration_time:.2f}s")
            
            return final_output, True
            
        except Exception as e:
            logger.error(f"Post-processing integration failed: {e}")
            return {"error": str(e)}, False
    
    def _prepare_translation_state(self, state: SmartWorkflowState, created_content: CreatedContent) -> Dict:
        """准备翻译状态"""
        logger.debug("Preparing translation state")
        
        # 模拟现有工作流的状态结构
        translation_state = {
            "language": self.language,
            "final_output": {
                "broadcast_title": created_content.broadcast_title,
                "full_broadcast_text": created_content.full_broadcast_text,
                "broadcast_duration": created_content.broadcast_duration,
                "tone_style": created_content.tone_style,
                "target_audience": created_content.target_audience,
                "generated_at": created_content.generated_at
            },
            "reference_script": state.reference_text,
            "lang_check_attempts": 0,
            "polish_attempts": 0,
            "error": None
        }
        
        return translation_state
    
    async def _execute_translation(self, translation_state: Dict) -> Dict:
        """执行翻译"""
        logger.debug("Executing translation")
        
        text_to_translate = translation_state["final_output"].get("full_broadcast_text", "")
        target_lang = translation_state.get("language", "English")
        
        if not text_to_translate:
            translation_state["error"] = "No text to translate"
            return translation_state
        
        # 使用与原有工作流相同的翻译逻辑
        max_attempts = self.config.max_translation_retries
        for attempt in range(max_attempts):
            try:
                prompt = (
                    f"Please translate the following text into {target_lang}, keeping the original meaning and style.\n"
                    f"Output only the translated text, no explanations.\n\n[Text]\n{text_to_translate}"
                )
                
                response = await self._safe_llm_call_async(prompt, f"Translation attempt {attempt + 1}")
                
                if response is None:
                    continue
                
                translated = str(response.content).strip()
                if translated and translated != text_to_translate:
                    translation_state["final_output"]["full_broadcast_text"] = translated
                    translation_state["error"] = None
                    logger.info(f"Translation successful on attempt {attempt + 1}")
                    return translation_state
                    
            except Exception as e:
                logger.warning(f"Translation attempt {attempt + 1} failed: {e}")
        
        logger.warning("Translation failed after all attempts")
        # 不设置错误，让原文继续流程
        return translation_state
    
    async def _execute_polishing(self, translation_state: Dict) -> Dict:
        """执行润色和字数控制"""
        logger.debug("Executing polishing and length control")
        
        original_text = translation_state["final_output"].get("full_broadcast_text", "")
        if not original_text:
            return translation_state
        
        lang = translation_state.get("language", "").strip().lower()
        has_limit = lang.startswith("english")
        max_words = self.config.word_limit_english if has_limit else None
        
        max_attempts = self.config.max_polish_attempts
        
        for attempt in range(max_attempts):
            try:
                # 执行润色和字数控制
                polished_text = await self._polish_and_enforce_length(
                    original_text,
                    language_hint=self.language,
                    max_words=max_words
                )
                
                if polished_text and polished_text.strip():
                    translation_state["final_output"]["full_broadcast_text"] = polished_text.strip()
                
                # 检查字数限制（如果是英文）
                if has_limit and max_words:
                    word_count = self._count_english_words(translation_state["final_output"]["full_broadcast_text"])
                    flexibility_limit = int(max_words * (1 + self.config.word_limit_flexibility))
                    
                    if word_count <= flexibility_limit:
                        translation_state["error"] = None
                        translation_state["polish_attempts"] = 0
                        logger.info(f"Polishing successful - word count: {word_count}/{max_words}")
                        return translation_state
                    else:
                        logger.warning(f"Still over limit after attempt {attempt + 1}: {word_count} words")
                        original_text = polished_text  # 用改进的版本继续尝试
                else:
                    # 非英文或无限制，润色完成
                    translation_state["error"] = None
                    return translation_state
                    
            except Exception as e:
                logger.warning(f"Polishing attempt {attempt + 1} failed: {e}")
        
        # 超过最大尝试次数后，不强制截断，直接放行
        translation_state["error"] = None
        translation_state["polish_attempts"] = 0
        logger.warning(f"Polishing max attempts reached, proceeding without further changes")
        
        return translation_state
    
    async def _execute_language_validation(self, translation_state: Dict) -> Dict:
        """执行语言验证"""
        logger.debug("Executing language validation")
        
        text = translation_state["final_output"].get("full_broadcast_text", "")
        target_lang = translation_state.get("language", "English")
        
        if not text:
            translation_state["error"] = "No text for language validation"
            return translation_state
        
        max_attempts = self.config.max_validation_retries
        
        for attempt in range(max_attempts):
            try:
                prompt = f"Please determine whether the following text is in {target_lang}. Answer only 'Yes' or 'No':\n\n{text}"
                
                response = await self._safe_llm_call_async(prompt, f"Language validation attempt {attempt + 1}")
                
                if response is None:
                    continue
                
                answer = str(response.content).strip()
                
                if answer == "Yes":
                    translation_state["error"] = None
                    translation_state["lang_check_attempts"] = 0
                    logger.info(f"Language validation successful: {target_lang}")
                    return translation_state
                else:
                    logger.warning(f"Language validation failed on attempt {attempt + 1}: expected {target_lang}")
                    
            except Exception as e:
                logger.warning(f"Language validation attempt {attempt + 1} failed: {e}")
        
        # 验证失败后的处理
        translation_state["error"] = f"Language validation failed after {max_attempts} attempts"
        logger.error(translation_state["error"])
        
        return translation_state
    
    async def _format_integrated_output(self, 
                                      translation_state: Dict,
                                      created_content: CreatedContent,
                                      quality_assessment: ContentQualityAssessment,
                                      original_state: SmartWorkflowState) -> Dict[str, Any]:
        """格式化整合的最终输出"""
        logger.debug("Formatting integrated output")
        
        final_output = translation_state["final_output"].copy()
        
        # 添加智能工作流的元数据
        final_output["metadata"] = {
            # 原有元数据
            "generation_time": datetime.now().isoformat(),
            "workflow_version": "3.0_smart",
            "language": self.language,
            "retry_stats": self.get_retry_stats(),
            
            # 智能工作流元数据
            "smart_workflow": {
                "reference_text_analysis": {
                    "core_topics": original_state.reference_analysis.core_topics if original_state.reference_analysis else [],
                    "target_audience": original_state.reference_analysis.target_audience if original_state.reference_analysis else "general"
                },
                "content_selection": {
                    "total_news_processed": len(original_state.all_news_raw) if original_state.all_news_raw else 0,
                    "clusters_created": len(original_state.topic_clusters) if original_state.topic_clusters else 0,
                    "news_selected": len(original_state.selected_news) if original_state.selected_news else 0
                },
                "content_creation": {
                    "content_metadata": created_content.content_metadata,
                    "quality_score": created_content.quality_score,
                    "innovation_points": created_content.innovation_points
                },
                "quality_assessment": {
                    "overall_quality": quality_assessment.overall_quality.value,
                    "quality_score": quality_assessment.quality_score,
                    "accuracy_score": quality_assessment.accuracy_score,
                    "completeness_score": quality_assessment.completeness_score,
                    "clarity_score": quality_assessment.clarity_score,
                    "engagement_score": quality_assessment.engagement_score,
                    "strengths": quality_assessment.strengths,
                    "weaknesses": quality_assessment.weaknesses
                },
                "post_processing": {
                    "translation_applied": self.language.lower() != "english",
                    "polishing_applied": True,
                    "language_validated": translation_state.get("error") is None,
                    "final_word_count": self._count_english_words(final_output.get("full_broadcast_text", ""))
                }
            }
        }
        
        # 添加处理状态
        if translation_state.get("error"):
            final_output["processing_warnings"] = [translation_state["error"]]
        
        # 添加质量指标摘要
        final_output["quality_summary"] = {
            "overall_rating": quality_assessment.overall_quality.value,
            "confidence_score": quality_assessment.quality_score,
            "ready_for_broadcast": quality_assessment.quality_score >= self.config.quality_threshold
        }
        
        return final_output
    
    async def _polish_and_enforce_length(self, 
                                       text: str, 
                                       language_hint: str = "English", 
                                       max_words: Optional[int] = None) -> str:
        """润色并控制长度"""
        if not text:
            return text
        
        constraints = ""
        limit_header = ""
        
        if max_words and isinstance(max_words, int) and max_words > 0:
            constraints = (
                "- If a word limit is provided, the final text MUST have at most the specified number of English words.\n"
                "- Prefer concise summarization while preserving key facts and structure if needed to meet the limit.\n"
            )
            limit_header = f"[Word Limit]: {max_words}\n"
        
        prompt = (
            "You are an expert copy editor for news broadcast scripts.\n"
            "Task: lightly polish the script and ensure clarity and fluency while preserving facts, numbers, names, and dates.\n"
            "Strict rules:\n"
            "- Do not change facts, numbers, names, or dates.\n"
            "- Preserve the original logical structure and segment order as much as possible.\n"
            "- Keep the original language and tone; do not add commentary.\n"
            "- Output only the final plain text; do not include explanations, metadata, or JSON.\n"
            + constraints +
            "\nEditing guidelines:\n"
            "- Normalize punctuation and spacing for the target language.\n"
            "- Fix run-on sentences and fragments.\n"
            "- Remove redundancy and repeated sentences.\n\n"
            f"[Language Hint]: {language_hint}\n"
            + limit_header +
            f"[Text]\n{text}"
        )
        
        response = await self._safe_llm_call_async(prompt, "Polish and length control")
        
        if response is None:
            return text
        
        polished = str(response.content).strip()
        return polished if polished else text
    
    def _count_english_words(self, text: str) -> int:
        """统计英文单词数"""
        if not isinstance(text, str) or not text:
            return 0
        tokens = re.findall(r"[A-Za-z]+(?:'[A-Za-z]+)?", text)
        return len(tokens)
    
    async def _safe_llm_call_async(self, prompt: str, operation_name: str) -> Optional[Any]:
        """安全的异步LLM调用"""
        try:
            response = await self.llm.ainvoke([HumanMessage(content=prompt)])
            return response
        except Exception as e:
            logger.error(f"LLM call failed for {operation_name}: {e}")
            return None