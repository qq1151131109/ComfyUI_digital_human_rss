#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Content Creator
智能内容创作器 - LLM驱动的高质量新闻内容生成
"""
import json
import uuid
import time
from typing import Dict, List, Optional, Tuple, Any
from dataclasses import dataclass
from datetime import datetime

from langchain_core.messages import HumanMessage
from core.logger.logger_config import get_logger
from core.models.smart_workflow_state import NewsItem, ReferenceAnalysis, CreatedContent
from core.models.content_models import ContentCreationStrategy, ContentQualityAssessment, QualityLevel
from core.utils.utils import safe_json_parse

logger = get_logger("content_creator")


@dataclass
class CreationConfig:
    """内容创作配置"""
    max_word_count: int = 800
    min_word_count: int = 200
    quality_threshold: float = 0.7
    creativity_level: str = "balanced"  # conservative, balanced, creative, innovative
    fact_check_enabled: bool = True
    style_adaptation_strength: float = 0.8
    max_retries: int = 3


class ContentCreator:
    """智能内容创作器"""
    
    def __init__(self, llm_instance, config: Optional[CreationConfig] = None):
        """
        初始化内容创作器
        
        Args:
            llm_instance: LLM实例
            config: 创作配置
        """
        self.llm = llm_instance
        self.config = config or CreationConfig()
        self.execution_id = str(uuid.uuid4())
        
        logger.info(f"ContentCreator initialized - ID: {self.execution_id}")
    
    async def create_high_quality_content(self, 
                                        reference_text: str,
                                        reference_analysis: ReferenceAnalysis,
                                        selected_news: List[NewsItem],
                                        selection_strategy: Dict) -> Tuple[CreatedContent, ContentQualityAssessment]:
        """
        创建高质量内容
        
        Args:
            reference_text: 参考文案原文
            reference_analysis: 参考文案分析结果
            selected_news: 选中的新闻
            selection_strategy: 选择策略
            
        Returns:
            Tuple[CreatedContent, ContentQualityAssessment]: (创作内容, 质量评估)
        """
        start_time = time.time()
        logger.info(f"Starting high-quality content creation with {len(selected_news)} news sources")
        
        try:
            # Phase 1: 内容规划和策略制定
            logger.info("Phase 1: Content planning and strategy development")
            content_strategy = await self._develop_content_strategy(
                reference_text, reference_analysis, selected_news, selection_strategy
            )
            
            # Phase 2: 核心内容生成
            logger.info("Phase 2: Core content generation")
            draft_content = await self._generate_core_content(
                reference_text, reference_analysis, selected_news, content_strategy
            )
            
            # Phase 3: 内容优化和精炼
            logger.info("Phase 3: Content optimization and refinement")
            refined_content = await self._refine_and_optimize_content(
                reference_text, reference_analysis, draft_content, content_strategy
            )
            
            # Phase 4: 质量评估和验证
            logger.info("Phase 4: Quality assessment and validation")
            quality_assessment = await self._assess_content_quality(
                reference_text, reference_analysis, refined_content
            )
            
            # Phase 5: 最终润色和完善
            logger.info("Phase 5: Final polishing and completion")
            final_content = await self._finalize_content(
                refined_content, quality_assessment, reference_analysis
            )
            
            creation_time = time.time() - start_time
            logger.info(f"Content creation completed in {creation_time:.2f}s - Quality score: {quality_assessment.quality_score:.3f}")
            
            return final_content, quality_assessment
            
        except Exception as e:
            logger.error(f"Content creation failed: {e}")
            raise
    
    async def _develop_content_strategy(self, 
                                      reference_text: str,
                                      reference_analysis: ReferenceAnalysis,
                                      selected_news: List[NewsItem],
                                      selection_strategy: Dict) -> ContentCreationStrategy:
        """制定内容创作策略"""
        logger.debug("Developing content creation strategy")
        
        # 准备策略制定的输入数据
        strategy_input = {
            "reference_features": {
                "core_topics": reference_analysis.core_topics,
                "content_structure": reference_analysis.content_structure,
                "writing_style": reference_analysis.writing_style,
                "narrative_angle": reference_analysis.narrative_angle,
                "target_audience": reference_analysis.target_audience,
                "information_density": reference_analysis.information_density
            },
            "news_materials": [
                {
                    "title": news.title,
                    "summary": news.summary[:200],
                    "source": news.source_name,
                    "category": news.source_category,
                    "content_length": len(news.full_text)
                } for news in selected_news
            ],
            "selection_insights": selection_strategy.get("strategy_overview", {}),
            "creation_constraints": {
                "max_words": self.config.max_word_count,
                "min_words": self.config.min_word_count,
                "creativity_level": self.config.creativity_level,
                "quality_threshold": self.config.quality_threshold
            }
        }
        
        prompt = f'''
        作为专业的内容创作策略师，请基于参考文案分析和新闻素材，制定详细的内容创作策略：

        【策略输入数据】
        {json.dumps(strategy_input, ensure_ascii=False, indent=2)}

        【参考文案原文片段】（用于风格参考）
        {reference_text[:500]}...

        请返回JSON格式的详细创作策略：
        {{
            "strategy_name": "深度模仿与智能创新策略",
            "approach": "基于参考文案风格的新闻内容重构",
            "content_structure": {{
                "opening_strategy": "开头策略和具体方法",
                "body_organization": "主体组织方式",
                "transition_techniques": ["过渡技巧1", "过渡技巧2"],
                "conclusion_approach": "结尾方式",
                "information_flow": "信息流动设计"
            }},
            "section_allocation": {{
                "introduction": 0.15,
                "main_content": 0.7,
                "analysis_insight": 0.1,
                "conclusion": 0.05
            }},
            "narrative_flow": [
                "叙述步骤1：引入主题",
                "叙述步骤2：展开核心内容",
                "叙述步骤3：深度分析",
                "叙述步骤4：总结升华"
            ],
            "tone_guidance": {{
                "primary_tone": "参考文案的主要语调",
                "emotional_register": "情感层次",
                "formality_level": "正式程度",
                "engagement_style": "参与方式",
                "authority_projection": "权威性体现"
            }},
            "style_requirements": [
                "严格遵循参考文案的句式结构",
                "保持相同的段落组织方式",
                "使用类似的过渡词和连接词",
                "维持一致的信息密度",
                "复制特定的表达习惯"
            ],
            "language_level": "与参考文案保持一致的语言水平",
            "key_points": [
                "必须包含的核心要点1",
                "必须包含的核心要点2",
                "必须包含的核心要点3"
            ],
            "must_include": [
                "来自选定新闻的关键信息",
                "参考文案风格的标志性表达",
                "目标受众关心的要素"
            ],
            "should_avoid": [
                "偏离参考文案风格的表达",
                "过于创新而失去一致性",
                "信息密度不匹配的内容"
            ],
            "quality_criteria": {{
                "style_consistency": "风格一致性标准",
                "content_accuracy": "内容准确性要求",
                "narrative_coherence": "叙述连贯性标准",
                "audience_engagement": "受众参与度要求"
            }},
            "success_metrics": {{
                "style_similarity": 0.9,
                "content_quality": 0.85,
                "information_completeness": 0.88,
                "readability": 0.82
            }},
            "innovation_targets": [
                "在保持风格一致性的前提下融入新信息",
                "通过新闻素材丰富原有叙述框架",
                "提供新的事实支撑和案例"
            ],
            "creative_constraints": [
                "不得改变参考文案的基本叙述结构",
                "必须保持相同的语言特征",
                "创新点必须服务于整体一致性"
            ]
        }}

        策略制定原则：
        1. **深度模仿优先**：确保生成内容在风格上与参考文案高度一致
        2. **智能内容整合**：有机融合新闻素材，避免生硬拼接
        3. **质量控制严格**：每个环节都有明确的质量标准
        4. **受众适配精准**：确保内容符合目标受众特征
        5. **创新适度平衡**：在一致性框架内进行适度创新

        请确保策略详细、可执行、具有指导价值。
        '''
        
        for attempt in range(self.config.max_retries):
            try:
                response = await self._safe_llm_call_async(prompt, f"Content strategy development attempt {attempt + 1}")
                if response:
                    result = safe_json_parse(str(response.content))
                    if result:
                        return ContentCreationStrategy(
                            strategy_name=result.get('strategy_name', 'Standard Creation Strategy'),
                            approach=result.get('approach', 'Balanced approach'),
                            content_structure=result.get('content_structure', {}),
                            section_allocation=result.get('section_allocation', {}),
                            narrative_flow=result.get('narrative_flow', []),
                            tone_guidance=result.get('tone_guidance', {}),
                            style_requirements=result.get('style_requirements', []),
                            language_level=result.get('language_level', 'standard'),
                            key_points=result.get('key_points', []),
                            must_include=result.get('must_include', []),
                            should_avoid=result.get('should_avoid', []),
                            quality_criteria=result.get('quality_criteria', {}),
                            success_metrics=result.get('success_metrics', {}),
                            innovation_targets=result.get('innovation_targets', []),
                            creative_constraints=result.get('creative_constraints', [])
                        )
            except Exception as e:
                logger.warning(f"Strategy development attempt {attempt + 1} failed: {e}")
        
        # 返回默认策略
        return ContentCreationStrategy(
            strategy_name="Default Strategy",
            approach="Standard content creation approach",
            content_structure={},
            section_allocation={},
            narrative_flow=[],
            tone_guidance={},
            style_requirements=[],
            language_level="standard",
            key_points=[],
            must_include=[],
            should_avoid=[],
            quality_criteria={},
            success_metrics={},
            innovation_targets=[],
            creative_constraints=[]
        )
    
    async def _generate_core_content(self, 
                                   reference_text: str,
                                   reference_analysis: ReferenceAnalysis,
                                   selected_news: List[NewsItem],
                                   content_strategy: ContentCreationStrategy) -> Dict:
        """生成核心内容"""
        logger.debug("Generating core content")
        
        # 准备内容生成的全面输入
        generation_input = {
            "reference_text_sample": reference_text,
            "reference_analysis": {
                "core_topics": reference_analysis.core_topics,
                "writing_style": reference_analysis.writing_style,
                "narrative_angle": reference_analysis.narrative_angle,
                "content_structure": reference_analysis.content_structure,
                "key_keywords": reference_analysis.key_keywords
            },
            "news_sources": [
                {
                    "title": news.title,
                    "summary": news.summary,
                    "content_preview": news.full_text[:400],
                    "source": news.source_name,
                    "published": news.published
                } for news in selected_news
            ],
            "creation_strategy": {
                "approach": content_strategy.approach,
                "narrative_flow": content_strategy.narrative_flow,
                "style_requirements": content_strategy.style_requirements,
                "key_points": content_strategy.key_points
            }
        }
        
        prompt = f'''
        作为专业的内容创作大师，请基于参考文案和新闻素材创作高质量的新闻内容：

        【完整创作指导】
        {json.dumps(generation_input, ensure_ascii=False, indent=2)}

        【参考文案全文】（请深度分析并模仿其风格）
        {reference_text}

        请返回JSON格式的完整内容创作：
        {{
            "broadcast_title": "简洁有力的标题，体现核心主题",
            "full_broadcast_text": "完整的新闻内容，严格按照参考文案风格创作",
            "broadcast_duration": "预估播报时长",
            "tone_style": "与参考文案一致的语调风格",
            "target_audience": "目标受众描述",
            "generated_at": "{datetime.now().isoformat()}",
            "content_metadata": {{
                "word_count": "实际字数统计",
                "paragraph_count": "段落数量",
                "key_topics_covered": ["覆盖的主要话题"],
                "news_sources_used": ["使用的新闻源"],
                "style_adaptation_notes": "风格适配说明",
                "content_innovation_points": ["内容创新点"],
                "quality_indicators": {{
                    "style_consistency": 0.92,
                    "content_coherence": 0.88,
                    "information_accuracy": 0.95,
                    "narrative_flow": 0.89
                }}
            }},
            "quality_score": 0.9,
            "innovation_points": [
                "创新点1：融合了最新的相关发展",
                "创新点2：提供了新的分析角度",
                "创新点3：增加了权威信息来源"
            ],
            "creation_notes": {{
                "style_replication_strategy": "风格复制策略说明",
                "content_integration_approach": "内容整合方法",
                "quality_assurance_measures": "质量保证措施",
                "potential_improvements": ["可能的改进方向"]
            }}
        }}

        **创作要求（极其重要）**：

        1. **深度风格模仿**：
           - 仔细分析参考文案的句式结构、段落组织、过渡方式
           - 完全复制其语言特征、表达习惯、信息呈现方式
           - 保持相同的语调、节奏、专业术语使用方式
           - 维持一致的信息密度和复杂度水平

        2. **智能内容整合**：
           - 将新闻素材无缝融入参考文案的叙述框架
           - 保持逻辑连贯性和信息完整性
           - 确保所有引用的信息准确可靠
           - 避免简单的拼接，要做到有机融合

        3. **质量控制严格**：
           - 内容长度控制在{self.config.min_word_count}-{self.config.max_word_count}字之间
           - 确保语法正确、表达流畅、逻辑清晰
           - 保持客观中性的新闻立场
           - 提供充实的信息价值

        4. **创新适度平衡**：
           - 在保持风格一致性的前提下融入新信息
           - 提供新的事实支撑和数据更新
           - 增加时效性强的相关内容
           - 避免偏离原有的叙述框架

        请确保创作的内容既保持了参考文案的精髓，又融合了最新的新闻信息，实现高质量的内容创作。
        '''
        
        for attempt in range(self.config.max_retries):
            try:
                response = await self._safe_llm_call_async(prompt, f"Core content generation attempt {attempt + 1}")
                if response:
                    result = safe_json_parse(str(response.content))
                    if result and 'full_broadcast_text' in result:
                        logger.info(f"Core content generated - {len(result.get('full_broadcast_text', ''))} characters")
                        return result
            except Exception as e:
                logger.warning(f"Core content generation attempt {attempt + 1} failed: {e}")
        
        # 返回基础内容
        return {
            "broadcast_title": "新闻播报",
            "full_broadcast_text": "基于所选新闻素材创作的内容...",
            "broadcast_duration": "5分钟",
            "tone_style": "专业",
            "target_audience": "普通观众",
            "generated_at": datetime.now().isoformat(),
            "content_metadata": {},
            "quality_score": 0.6,
            "innovation_points": []
        }
    
    async def _refine_and_optimize_content(self, 
                                         reference_text: str,
                                         reference_analysis: ReferenceAnalysis,
                                         draft_content: Dict,
                                         content_strategy: ContentCreationStrategy) -> Dict:
        """精炼和优化内容"""
        logger.debug("Refining and optimizing content")
        
        refinement_input = {
            "original_reference": reference_text[:600],
            "draft_content": draft_content.get('full_broadcast_text', ''),
            "style_requirements": content_strategy.style_requirements,
            "quality_criteria": content_strategy.quality_criteria,
            "target_metrics": content_strategy.success_metrics
        }
        
        prompt = f'''
        作为内容精修专家，请对初稿进行深度优化，确保达到发布标准：

        【优化输入】
        {json.dumps(refinement_input, ensure_ascii=False, indent=2)}

        请返回JSON格式的优化结果：
        {{
            "refined_content": {{
                "broadcast_title": "优化后的标题",
                "full_broadcast_text": "完全优化的正文内容",
                "broadcast_duration": "精确的时长估算",
                "tone_style": "最终确定的风格",
                "target_audience": "精准的受众定位"
            }},
            "optimization_summary": {{
                "major_improvements": ["主要改进点"],
                "style_adjustments": ["风格调整"],
                "content_enhancements": ["内容增强"],
                "quality_upgrades": ["质量提升"]
            }},
            "quality_metrics": {{
                "style_consistency": 0.95,
                "readability": 0.92,
                "information_accuracy": 0.98,
                "engagement_potential": 0.87
            }},
            "final_assessment": {{
                "strengths": ["内容优点"],
                "potential_concerns": ["潜在问题"],
                "publication_readiness": 0.93
            }}
        }}

        优化重点：
        1. **风格一致性**：确保与参考文案完美匹配
        2. **内容流畅性**：优化句子结构和段落连接
        3. **信息准确性**：验证所有事实和数据
        4. **可读性提升**：改善表达清晰度
        5. **受众适配性**：确保符合目标读者需求

        请确保优化后的内容达到发布标准。
        '''
        
        for attempt in range(self.config.max_retries):
            try:
                response = await self._safe_llm_call_async(prompt, f"Content refinement attempt {attempt + 1}")
                if response:
                    result = safe_json_parse(str(response.content))
                    if result and 'refined_content' in result:
                        # 合并优化结果
                        refined_content = draft_content.copy()
                        refined_content.update(result['refined_content'])
                        refined_content['optimization_summary'] = result.get('optimization_summary', {})
                        return refined_content
            except Exception as e:
                logger.warning(f"Content refinement attempt {attempt + 1} failed: {e}")
        
        # 如果优化失败，返回原始内容
        return draft_content
    
    async def _assess_content_quality(self, 
                                    reference_text: str,
                                    reference_analysis: ReferenceAnalysis,
                                    content: Dict) -> ContentQualityAssessment:
        """评估内容质量"""
        logger.debug("Assessing content quality")
        
        assessment_input = {
            "reference_sample": reference_text[:500],
            "created_content": content.get('full_broadcast_text', ''),
            "content_metadata": content.get('content_metadata', {}),
            "reference_features": {
                "writing_style": reference_analysis.writing_style,
                "target_audience": reference_analysis.target_audience,
                "content_depth": reference_analysis.content_depth
            }
        }
        
        prompt = f'''
        作为内容质量评估专家，请对创作内容进行全面质量评估：

        【评估输入】
        {json.dumps(assessment_input, ensure_ascii=False, indent=2)}

        请返回JSON格式的详细质量评估：
        {{
            "overall_quality": "excellent",
            "quality_score": 0.88,
            "accuracy_score": 0.95,
            "completeness_score": 0.92,
            "clarity_score": 0.89,
            "engagement_score": 0.85,
            "originality_score": 0.78,
            "style_consistency": 0.93,
            "strengths": [
                "风格与参考文案高度一致",
                "信息准确且时效性强",
                "逻辑结构清晰完整",
                "语言表达流畅自然"
            ],
            "weaknesses": [
                "某些表达可以更加精炼",
                "个别过渡可以更加自然"
            ],
            "improvement_suggestions": [
                "建议在第二段增加更多具体细节",
                "可以适当调整结尾的呼应方式"
            ],
            "factual_issues": [],
            "structural_issues": [],
            "language_issues": [],
            "compliance_check": {{
                "style_guideline_adherence": 0.94,
                "content_policy_compliance": 1.0,
                "accuracy_verification": 0.97,
                "audience_appropriateness": 0.91
            }},
            "publication_recommendation": {{
                "ready_for_publication": true,
                "confidence_level": 0.89,
                "recommended_actions": ["轻微文字优化后可发布"]
            }}
        }}

        评估维度：
        1. **准确性**：事实、数据、引用的准确程度
        2. **完整性**：信息覆盖的全面程度
        3. **清晰度**：表达的清晰和易理解程度
        4. **吸引力**：内容的趣味性和参与度
        5. **原创性**：在模仿基础上的创新程度
        6. **风格一致性**：与参考文案的匹配程度

        请确保评估客观、准确、建设性。
        '''
        
        for attempt in range(self.config.max_retries):
            try:
                response = await self._safe_llm_call_async(prompt, f"Quality assessment attempt {attempt + 1}")
                if response:
                    result = safe_json_parse(str(response.content))
                    if result:
                        overall_quality = result.get('overall_quality', 'good')
                        quality_enum = QualityLevel.GOOD
                        if overall_quality == 'excellent':
                            quality_enum = QualityLevel.EXCELLENT
                        elif overall_quality == 'acceptable':
                            quality_enum = QualityLevel.ACCEPTABLE
                        elif overall_quality == 'poor':
                            quality_enum = QualityLevel.POOR
                        
                        return ContentQualityAssessment(
                            overall_quality=quality_enum,
                            quality_score=result.get('quality_score', 0.7),
                            accuracy_score=result.get('accuracy_score', 0.8),
                            completeness_score=result.get('completeness_score', 0.8),
                            clarity_score=result.get('clarity_score', 0.8),
                            engagement_score=result.get('engagement_score', 0.7),
                            originality_score=result.get('originality_score', 0.7),
                            style_consistency=result.get('style_consistency', 0.8),
                            strengths=result.get('strengths', []),
                            weaknesses=result.get('weaknesses', []),
                            improvement_suggestions=result.get('improvement_suggestions', []),
                            factual_issues=result.get('factual_issues', []),
                            structural_issues=result.get('structural_issues', []),
                            language_issues=result.get('language_issues', [])
                        )
            except Exception as e:
                logger.warning(f"Quality assessment attempt {attempt + 1} failed: {e}")
        
        # 返回默认评估
        return ContentQualityAssessment(
            overall_quality=QualityLevel.GOOD,
            quality_score=0.7,
            accuracy_score=0.8,
            completeness_score=0.8,
            clarity_score=0.8,
            engagement_score=0.7,
            originality_score=0.7,
            style_consistency=0.8
        )
    
    async def _finalize_content(self, 
                              content: Dict,
                              quality_assessment: ContentQualityAssessment,
                              reference_analysis: ReferenceAnalysis) -> CreatedContent:
        """最终确定内容"""
        logger.debug("Finalizing content")
        
        # 根据质量评估进行最后调整（如果需要）
        final_content = content.copy()
        
        # 如果质量评分较低，可以进行额外的优化
        if quality_assessment.quality_score < self.config.quality_threshold:
            logger.warning(f"Content quality below threshold: {quality_assessment.quality_score}")
            # 这里可以添加额外的优化逻辑
        
        # 创建最终的CreatedContent对象
        created_content = CreatedContent(
            broadcast_title=final_content.get('broadcast_title', '智能新闻播报'),
            full_broadcast_text=final_content.get('full_broadcast_text', ''),
            broadcast_duration=final_content.get('broadcast_duration', '5分钟'),
            tone_style=final_content.get('tone_style', '专业'),
            target_audience=final_content.get('target_audience', '普通观众'),
            generated_at=datetime.now().isoformat(),
            content_metadata=final_content.get('content_metadata', {}),
            quality_score=quality_assessment.quality_score,
            innovation_points=final_content.get('innovation_points', []),
            source_attribution=final_content.get('source_attribution', [])
        )
        
        logger.info(f"Content finalized - Title: {created_content.broadcast_title}")
        return created_content
    
    async def _safe_llm_call_async(self, prompt: str, operation_name: str) -> Optional[Any]:
        """安全的异步LLM调用"""
        try:
            response = await self.llm.ainvoke([HumanMessage(content=prompt)])
            return response
        except Exception as e:
            logger.error(f"LLM call failed for {operation_name}: {e}")
            return None