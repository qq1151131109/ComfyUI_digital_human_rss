#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Reference Content Analyzer
参考内容分析器 - LLM驱动的深度文案分析和集群匹配
"""
import json
import uuid
import time
from typing import Dict, List, Optional, Tuple, Any
from dataclasses import dataclass

from langchain_core.messages import HumanMessage
from core.logger.logger_config import get_logger
from core.models.smart_workflow_state import ReferenceAnalysis
from core.models.content_models import TopicClusterAdvanced, RelevanceAnalysis
from core.utils.utils import safe_json_parse

logger = get_logger("reference_analyzer")


@dataclass
class AnalysisConfig:
    """分析配置"""
    max_retries: int = 3
    confidence_threshold: float = 0.7
    detail_level: str = "comprehensive"  # basic, standard, comprehensive, expert
    

class ReferenceContentAnalyzer:
    """参考内容分析器"""
    
    def __init__(self, llm_instance, config: Optional[AnalysisConfig] = None):
        """
        初始化参考内容分析器
        
        Args:
            llm_instance: LLM实例
            config: 分析配置
        """
        self.llm = llm_instance
        self.config = config or AnalysisConfig()
        self.execution_id = str(uuid.uuid4())
        
        logger.info(f"ReferenceContentAnalyzer initialized - ID: {self.execution_id}")
    
    async def comprehensive_analysis(self, reference_text: str) -> Tuple[ReferenceAnalysis, float]:
        """
        对参考文案进行全面分析
        
        Args:
            reference_text: 参考文案
            
        Returns:
            Tuple[ReferenceAnalysis, float]: (分析结果, 置信度)
        """
        start_time = time.time()
        logger.info(f"Starting comprehensive reference analysis - length: {len(reference_text)} chars")
        
        try:
            # Phase 1: 基础内容分析
            basic_analysis = await self._perform_basic_analysis(reference_text)
            
            # Phase 2: 深度结构分析  
            structural_analysis = await self._perform_structural_analysis(reference_text, basic_analysis)
            
            # Phase 3: 风格和语言特征分析
            style_analysis = await self._perform_style_analysis(reference_text)
            
            # Phase 4: 语义和主题深度分析
            semantic_analysis = await self._perform_semantic_analysis(reference_text)
            
            # Phase 5: 整合分析结果
            integrated_analysis = await self._integrate_analysis_results(
                reference_text, basic_analysis, structural_analysis, style_analysis, semantic_analysis
            )
            
            # Phase 6: 质量评估和置信度计算
            confidence_score = await self._calculate_analysis_confidence(integrated_analysis, reference_text)
            
            analysis_time = time.time() - start_time
            logger.info(f"Comprehensive analysis completed in {analysis_time:.2f}s - confidence: {confidence_score:.3f}")
            
            return integrated_analysis, confidence_score
            
        except Exception as e:
            logger.error(f"Comprehensive analysis failed: {e}")
            raise
    
    async def _perform_basic_analysis(self, reference_text: str) -> Dict:
        """执行基础内容分析"""
        logger.debug("Performing basic content analysis")
        
        prompt = f'''
        作为专业的内容分析师，请对以下参考文案进行基础分析：

        参考文案：
        {reference_text}

        请返回JSON格式的基础分析：
        {{
            "content_overview": {{
                "word_count": "估算字数",
                "sentence_count": "估算句数",
                "paragraph_count": "段落数",
                "reading_time": "预估阅读时间",
                "content_type": "内容类型（新闻报道/分析评论/特稿/简讯等）"
            }},
            "topic_identification": {{
                "primary_topic": "主要话题",
                "secondary_topics": ["次要话题1", "次要话题2"],
                "topic_breadth": "话题广度（single/narrow/broad/comprehensive）",
                "topic_depth": "话题深度（surface/moderate/deep/expert）"
            }},
            "key_information": {{
                "main_events": ["主要事件1", "主要事件2"],
                "key_entities": ["重要人物/机构/地点"],
                "dates_times": ["重要时间点"],
                "locations": ["相关地点"],
                "numbers_data": ["重要数字/数据"]
            }},
            "content_focus": {{
                "geographic_scope": "地理范围",
                "temporal_focus": "时间焦点",
                "audience_level": "受众层次",
                "perspective": "视角特点"
            }},
            "preliminary_assessment": {{
                "complexity_level": 0.7,
                "information_density": 0.8,
                "narrative_clarity": 0.9,
                "factual_content_ratio": 0.85
            }}
        }}

        分析要求：
        1. 准确识别内容的基本特征
        2. 提取核心信息要素
        3. 评估内容的复杂程度和信息密度
        4. 为后续深度分析提供基础
        '''
        
        for attempt in range(self.config.max_retries):
            try:
                response = await self._safe_llm_call_async(prompt, f"Basic analysis attempt {attempt + 1}")
                if response:
                    result = safe_json_parse(str(response.content))
                    if result:
                        return result
            except Exception as e:
                logger.warning(f"Basic analysis attempt {attempt + 1} failed: {e}")
        
        # 返回默认结果
        return {
            "content_overview": {"content_type": "news_report"},
            "topic_identification": {"primary_topic": "Unknown"},
            "key_information": {"main_events": [], "key_entities": []},
            "content_focus": {"geographic_scope": "unknown"},
            "preliminary_assessment": {"complexity_level": 0.5}
        }
    
    async def _perform_structural_analysis(self, reference_text: str, basic_analysis: Dict) -> Dict:
        """执行结构分析"""
        logger.debug("Performing structural analysis")
        
        prompt = f'''
        基于基础分析结果，对参考文案进行深度结构分析：

        参考文案：
        {reference_text}

        基础分析结果：
        {json.dumps(basic_analysis, ensure_ascii=False, indent=2)}

        请返回JSON格式的结构分析：
        {{
            "narrative_structure": {{
                "opening_style": "开头方式（直入主题/背景介绍/问题提出/故事性开头等）",
                "development_pattern": "展开模式（时间顺序/逻辑递进/对比分析/因果关系等）",
                "information_flow": "信息流动方式",
                "transition_techniques": ["过渡技巧1", "过渡技巧2"],
                "conclusion_approach": "结尾方式（总结/展望/呼吁/开放式等）"
            }},
            "content_organization": {{
                "main_sections": [
                    {{
                        "section_type": "导语/主体/背景/分析/结论",
                        "content_focus": "该部分重点内容",
                        "word_proportion": 0.2,
                        "function": "该部分功能作用"
                    }}
                ],
                "information_hierarchy": "信息层次结构",
                "emphasis_techniques": ["强调手法1", "强调手法2"]
            }},
            "logical_framework": {{
                "argument_structure": "论证结构",
                "evidence_types": ["证据类型1", "证据类型2"],
                "reasoning_pattern": "推理模式",
                "causality_chains": ["因果链条描述"]
            }},
            "structural_quality": {{
                "coherence_score": 0.85,
                "logical_consistency": 0.9,
                "information_balance": 0.8,
                "structural_complexity": 0.7
            }}
        }}

        分析要求：
        1. 深入分析内容的组织结构
        2. 识别信息的呈现模式和逻辑关系
        3. 评估结构的合理性和效果
        4. 为内容创作提供结构模板参考
        '''
        
        for attempt in range(self.config.max_retries):
            try:
                response = await self._safe_llm_call_async(prompt, f"Structural analysis attempt {attempt + 1}")
                if response:
                    result = safe_json_parse(str(response.content))
                    if result:
                        return result
            except Exception as e:
                logger.warning(f"Structural analysis attempt {attempt + 1} failed: {e}")
        
        return {
            "narrative_structure": {"opening_style": "standard"},
            "content_organization": {"main_sections": []},
            "logical_framework": {"argument_structure": "basic"},
            "structural_quality": {"coherence_score": 0.7}
        }
    
    async def _perform_style_analysis(self, reference_text: str) -> Dict:
        """执行风格分析"""
        logger.debug("Performing style analysis")
        
        prompt = f'''
        作为专业的文本风格分析师，请对参考文案进行全面的风格特征分析：

        参考文案：
        {reference_text}

        请返回JSON格式的风格分析：
        {{
            "language_characteristics": {{
                "vocabulary_level": "词汇水平（basic/intermediate/advanced/expert）",
                "sentence_complexity": "句式复杂度（simple/moderate/complex/varied）",
                "technical_terminology": "专业术语使用程度",
                "formality_level": "正式程度（casual/semi_formal/formal/academic）",
                "tone_characteristics": ["语调特征1", "语调特征2"]
            }},
            "writing_techniques": {{
                "narrative_voice": "叙述声音（第一人称/第三人称客观/第三人称全知等）",
                "point_of_view": "视角特点",
                "rhetorical_devices": ["修辞手法1", "修辞手法2"],
                "persuasion_strategies": ["说服策略1", "说服策略2"],
                "engagement_methods": ["读者参与方式"]
            }},
            "stylistic_patterns": {{
                "sentence_structure_patterns": ["句式模式描述"],
                "paragraph_organization": "段落组织特点",
                "rhythm_and_pace": "节奏和语调特点",
                "repetition_patterns": ["重复模式"],
                "variation_techniques": ["变化技巧"]
            }},
            "emotional_and_psychological": {{
                "emotional_tone": "情感基调（neutral/positive/negative/mixed）",
                "psychological_impact": "心理影响特点",
                "reader_engagement_level": "读者参与度",
                "persuasiveness": "说服力程度",
                "memorability_factors": ["记忆点因素"]
            }},
            "distinctive_features": {{
                "unique_expressions": ["独特表达方式"],
                "signature_phrases": ["标志性短语"],
                "stylistic_preferences": ["风格偏好"],
                "author_voice_markers": ["作者声音标记"]
            }},
            "style_quality_metrics": {{
                "clarity_score": 0.9,
                "engagement_score": 0.8,
                "sophistication_score": 0.7,
                "authenticity_score": 0.85,
                "consistency_score": 0.9
            }}
        }}

        分析要求：
        1. 深入分析语言使用特征和风格要素
        2. 识别独特的表达方式和写作技巧
        3. 评估风格的效果和影响力
        4. 提供可复制的风格特征描述
        '''
        
        for attempt in range(self.config.max_retries):
            try:
                response = await self._safe_llm_call_async(prompt, f"Style analysis attempt {attempt + 1}")
                if response:
                    result = safe_json_parse(str(response.content))
                    if result:
                        return result
            except Exception as e:
                logger.warning(f"Style analysis attempt {attempt + 1} failed: {e}")
        
        return {
            "language_characteristics": {"formality_level": "formal"},
            "writing_techniques": {"narrative_voice": "third_person"},
            "stylistic_patterns": {"sentence_structure_patterns": []},
            "emotional_and_psychological": {"emotional_tone": "neutral"},
            "distinctive_features": {"unique_expressions": []},
            "style_quality_metrics": {"clarity_score": 0.7}
        }
    
    async def _perform_semantic_analysis(self, reference_text: str) -> Dict:
        """执行语义分析"""
        logger.debug("Performing semantic analysis")
        
        prompt = f'''
        作为语义分析专家，请对参考文案进行深度语义和主题分析：

        参考文案：
        {reference_text}

        请返回JSON格式的语义分析：
        {{
            "thematic_analysis": {{
                "core_themes": ["核心主题1", "核心主题2"],
                "theme_relationships": "主题间关系",
                "theme_development": "主题展开方式",
                "thematic_depth": "主题深度评估",
                "universal_themes": ["普遍性主题"]
            }},
            "semantic_fields": {{
                "primary_semantic_domains": ["主要语义域1", "主要语义域2"],
                "semantic_associations": ["语义联想关系"],
                "conceptual_metaphors": ["概念隐喻"],
                "symbolic_elements": ["象征性元素"],
                "cultural_references": ["文化指涉"]
            }},
            "discourse_analysis": {{
                "discourse_type": "话语类型",
                "power_dynamics": "权力关系体现",
                "ideological_positioning": "意识形态定位",
                "social_context": "社会背景体现",
                "cultural_assumptions": ["文化假设"]
            }},
            "pragmatic_features": {{
                "communicative_purpose": "交际目的",
                "intended_effects": ["预期效果"],
                "audience_assumptions": "受众假设",
                "context_sensitivity": "语境敏感度",
                "implicatures": ["言外之意"]
            }},
            "semantic_quality": {{
                "conceptual_clarity": 0.85,
                "semantic_coherence": 0.9,
                "meaning_density": 0.8,
                "interpretive_richness": 0.7,
                "cultural_resonance": 0.75
            }}
        }}

        分析要求：
        1. 深入挖掘文本的语义层次和主题内涵
        2. 分析语言的社会文化维度
        3. 识别隐含意义和话语特征
        4. 评估语义效果和传播潜力
        '''
        
        for attempt in range(self.config.max_retries):
            try:
                response = await self._safe_llm_call_async(prompt, f"Semantic analysis attempt {attempt + 1}")
                if response:
                    result = safe_json_parse(str(response.content))
                    if result:
                        return result
            except Exception as e:
                logger.warning(f"Semantic analysis attempt {attempt + 1} failed: {e}")
        
        return {
            "thematic_analysis": {"core_themes": []},
            "semantic_fields": {"primary_semantic_domains": []},
            "discourse_analysis": {"discourse_type": "informative"},
            "pragmatic_features": {"communicative_purpose": "inform"},
            "semantic_quality": {"conceptual_clarity": 0.7}
        }
    
    async def _integrate_analysis_results(self, reference_text: str, basic_analysis: Dict, 
                                        structural_analysis: Dict, style_analysis: Dict, 
                                        semantic_analysis: Dict) -> ReferenceAnalysis:
        """整合分析结果"""
        logger.debug("Integrating analysis results")
        
        integration_prompt = f'''
        基于多层次分析结果，请整合生成完整的参考文案分析：

        基础分析：{json.dumps(basic_analysis, ensure_ascii=False)}
        结构分析：{json.dumps(structural_analysis, ensure_ascii=False)}
        风格分析：{json.dumps(style_analysis, ensure_ascii=False)}
        语义分析：{json.dumps(semantic_analysis, ensure_ascii=False)}

        请返回JSON格式的整合分析：
        {{
            "core_topics": ["核心话题1", "核心话题2"],
            "key_entities": ["关键实体1", "关键实体2"],
            "event_types": ["事件类型1", "事件类型2"],
            "geographic_focus": ["地理焦点1", "地理焦点2"],
            "time_frame": "时间框架",
            "content_depth": "内容深度",
            "writing_style": "写作风格综合描述",
            "target_audience": "目标受众",
            "key_keywords": ["关键词1", "关键词2", "关键词3"],
            "narrative_angle": "叙述角度",
            "information_density": "信息密度",
            "content_structure": {{
                "intro_pattern": "开头模式",
                "development_style": "展开风格",
                "conclusion_type": "结尾类型",
                "transition_methods": ["过渡方法"],
                "emphasis_techniques": ["强调技巧"]
            }}
        }}

        整合要求：
        1. 综合各层次分析结果
        2. 提取最重要的特征信息
        3. 确保结果的一致性和准确性
        4. 为后续匹配提供关键信息
        '''
        
        for attempt in range(self.config.max_retries):
            try:
                response = await self._safe_llm_call_async(integration_prompt, f"Integration attempt {attempt + 1}")
                if response:
                    result = safe_json_parse(str(response.content))
                    if result:
                        return ReferenceAnalysis(**result)
            except Exception as e:
                logger.warning(f"Integration attempt {attempt + 1} failed: {e}")
        
        # 返回基础分析结果
        return ReferenceAnalysis(
            core_topics=[basic_analysis.get("topic_identification", {}).get("primary_topic", "Unknown")],
            key_entities=basic_analysis.get("key_information", {}).get("key_entities", []),
            event_types=basic_analysis.get("key_information", {}).get("main_events", []),
            geographic_focus=[basic_analysis.get("content_focus", {}).get("geographic_scope", "unknown")],
            time_frame=basic_analysis.get("content_focus", {}).get("temporal_focus", "current"),
            content_depth=basic_analysis.get("topic_identification", {}).get("topic_depth", "moderate"),
            writing_style=style_analysis.get("language_characteristics", {}).get("formality_level", "formal"),
            target_audience=basic_analysis.get("content_focus", {}).get("audience_level", "general"),
            key_keywords=[],
            narrative_angle=style_analysis.get("writing_techniques", {}).get("narrative_voice", "third_person"),
            information_density=basic_analysis.get("preliminary_assessment", {}).get("information_density", "medium"),
            content_structure=structural_analysis.get("narrative_structure", {})
        )
    
    async def _calculate_analysis_confidence(self, analysis: ReferenceAnalysis, reference_text: str) -> float:
        """计算分析置信度"""
        confidence_factors = []
        
        # 基于内容长度的置信度
        text_length = len(reference_text)
        if text_length > 500:
            confidence_factors.append(0.9)
        elif text_length > 200:
            confidence_factors.append(0.7)
        else:
            confidence_factors.append(0.5)
        
        # 基于信息完整性的置信度
        completeness_score = 0
        if analysis.core_topics:
            completeness_score += 0.2
        if analysis.key_entities:
            completeness_score += 0.2
        if analysis.key_keywords:
            completeness_score += 0.2
        if analysis.content_structure:
            completeness_score += 0.2
        if analysis.geographic_focus:
            completeness_score += 0.2
        
        confidence_factors.append(completeness_score)
        
        # 计算最终置信度
        final_confidence = sum(confidence_factors) / len(confidence_factors)
        return min(1.0, max(0.0, final_confidence))
    
    async def evaluate_cluster_relevance(self, reference_analysis: ReferenceAnalysis, 
                                       clusters: Dict[str, TopicClusterAdvanced]) -> List[RelevanceAnalysis]:
        """
        评估集群与参考内容的相关性
        
        Args:
            reference_analysis: 参考内容分析结果
            clusters: 话题集群字典
            
        Returns:
            List[RelevanceAnalysis]: 相关性分析结果列表
        """
        logger.info(f"Evaluating cluster relevance for {len(clusters)} clusters")
        
        relevance_results = []
        
        for cluster_id, cluster in clusters.items():
            try:
                relevance_analysis = await self._analyze_single_cluster_relevance(
                    reference_analysis, cluster_id, cluster
                )
                relevance_results.append(relevance_analysis)
                
            except Exception as e:
                logger.error(f"Error analyzing relevance for cluster {cluster_id}: {e}")
                # 创建默认相关性分析
                default_analysis = RelevanceAnalysis(
                    overall_score=0.5,
                    semantic_similarity=0.5,
                    topic_alignment=0.5,
                    entity_overlap=0.0,
                    temporal_relevance=0.5,
                    geographic_match=0.5,
                    style_consistency=0.5,
                    content_depth_match=0.5,
                    recommendation_level="moderate_match"
                )
                relevance_results.append(default_analysis)
        
        # 按相关度排序
        relevance_results.sort(key=lambda x: x.overall_score, reverse=True)
        
        logger.info(f"Cluster relevance evaluation completed - {len(relevance_results)} results")
        return relevance_results
    
    async def _analyze_single_cluster_relevance(self, reference_analysis: ReferenceAnalysis, 
                                              cluster_id: str, cluster: TopicClusterAdvanced) -> RelevanceAnalysis:
        """分析单个集群的相关性"""
        
        prompt = f'''
        作为专业的内容相关性分析师，请评估参考文案与话题集群的匹配程度：

        【参考文案分析结果】
        - 核心话题: {reference_analysis.core_topics}
        - 关键实体: {reference_analysis.key_entities}
        - 事件类型: {reference_analysis.event_types}
        - 地理焦点: {reference_analysis.geographic_focus}
        - 时间框架: {reference_analysis.time_frame}
        - 内容深度: {reference_analysis.content_depth}
        - 写作风格: {reference_analysis.writing_style}
        - 关键词: {reference_analysis.key_keywords}

        【话题集群信息】
        - 集群ID: {cluster_id}
        - 集群名称: {cluster.cluster_name}
        - 核心话题: {cluster.core_topic}
        - 关键词: {cluster.keywords}
        - 实体: {cluster.entities}
        - 地理范围: {cluster.geographic_scope}
        - 话题类别: {cluster.topic_categories}
        - 新闻数量: {cluster.news_count}
        - 集群摘要: {cluster.cluster_summary}

        请返回JSON格式的详细相关性分析：
        {{
            "overall_score": 0.85,
            "semantic_similarity": 0.90,
            "topic_alignment": 0.88,
            "entity_overlap": 0.75,
            "temporal_relevance": 0.80,
            "geographic_match": 0.85,
            "style_consistency": 0.70,
            "content_depth_match": 0.82,
            "matching_keywords": ["匹配关键词1", "匹配关键词2"],
            "matching_entities": ["匹配实体1", "匹配实体2"],
            "matching_topics": ["匹配话题1", "匹配话题2"],
            "reasoning_chain": [
                "推理步骤1：主题高度相关",
                "推理步骤2：实体重叠显著", 
                "推理步骤3：地理范围匹配"
            ],
            "confidence_factors": [
                "置信因子1：话题匹配度高",
                "置信因子2：关键词重叠多"
            ],
            "uncertainty_factors": [
                "不确定因子1：时间背景略有差异",
                "不确定因子2：写作风格需要调整"
            ],
            "recommendation_level": "strong_match",
            "recommendation_reasons": [
                "推荐理由1：核心主题高度一致",
                "推荐理由2：具有丰富的创作素材"
            ],
            "potential_issues": [
                "潜在问题1：可能需要风格调整",
                "潜在问题2：时效性需要确认"
            ],
            "content_creation_potential": 0.88,
            "narrative_compatibility": 0.85,
            "innovation_opportunities": [
                "创新机会1：可以结合最新发展",
                "创新机会2：可以提供新的视角"
            ]
        }}

        相关性评估标准：
        1. **语义相似度**（权重25%）：核心概念和主题的相似程度
        2. **话题对齐度**（权重20%）：话题类别和焦点的匹配程度  
        3. **实体重叠度**（权重15%）：关键实体的重叠情况
        4. **时间相关性**（权重10%）：时间背景的匹配程度
        5. **地理匹配度**（权重10%）：地理范围的相关性
        6. **风格一致性**（权重10%）：写作风格的兼容性
        7. **内容深度匹配**（权重10%）：内容复杂度的适配性

        评分标准：
        - 0.9-1.0：极高匹配度
        - 0.8-0.9：高匹配度
        - 0.7-0.8：良好匹配度
        - 0.6-0.7：中等匹配度
        - 0.5-0.6：低匹配度
        - 0.0-0.5：不匹配

        推荐等级：
        - "strong_match"：强烈推荐，高度匹配
        - "moderate_match"：中度推荐，有一定匹配度
        - "weak_match"：弱推荐，匹配度较低
        - "no_match"：不推荐，不匹配

        请确保分析客观、全面、准确。
        '''
        
        for attempt in range(self.config.max_retries):
            try:
                response = await self._safe_llm_call_async(prompt, f"Cluster relevance analysis {cluster_id}")
                if response:
                    result = safe_json_parse(str(response.content))
                    if result:
                        return RelevanceAnalysis(**result)
            except Exception as e:
                logger.warning(f"Cluster relevance analysis attempt {attempt + 1} failed: {e}")
        
        # 返回默认分析
        return RelevanceAnalysis(
            overall_score=0.5,
            semantic_similarity=0.5,
            topic_alignment=0.5,
            entity_overlap=0.0,
            temporal_relevance=0.5,
            geographic_match=0.5,
            style_consistency=0.5,
            content_depth_match=0.5,
            recommendation_level="moderate_match"
        )
    
    async def _safe_llm_call_async(self, prompt: str, operation_name: str) -> Optional[Any]:
        """安全的异步LLM调用"""
        try:
            response = await self.llm.ainvoke([HumanMessage(content=prompt)])
            return response
        except Exception as e:
            logger.error(f"LLM call failed for {operation_name}: {e}")
            return None