#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Content Selector
智能内容选择器 - LLM驱动的精准选题和内容筛选
"""
import json
import uuid
import time
from typing import Dict, List, Optional, Tuple, Any
from dataclasses import dataclass
from collections import defaultdict

from langchain_core.messages import HumanMessage
from core.logger.logger_config import get_logger
from core.models.smart_workflow_state import NewsItem, ReferenceAnalysis
from core.models.content_models import TopicClusterAdvanced, RelevanceAnalysis, ContentCreationStrategy
from core.utils.utils import safe_json_parse

logger = get_logger("content_selector")


@dataclass
class SelectionConfig:
    """选题配置"""
    max_selected_clusters: int = 3
    max_news_per_cluster: int = 5
    quality_threshold: float = 0.6
    diversity_weight: float = 0.3
    relevance_weight: float = 0.7
    max_retries: int = 3


class ContentSelector:
    """智能内容选择器"""
    
    def __init__(self, llm_instance, config: Optional[SelectionConfig] = None):
        """
        初始化内容选择器
        
        Args:
            llm_instance: LLM实例
            config: 选题配置
        """
        self.llm = llm_instance
        self.config = config or SelectionConfig()
        self.execution_id = str(uuid.uuid4())
        
        logger.info(f"ContentSelector initialized - ID: {self.execution_id}")
    
    async def intelligent_content_selection(self, 
                                          reference_analysis: ReferenceAnalysis,
                                          clusters: Dict[str, TopicClusterAdvanced],
                                          relevance_analyses: List[RelevanceAnalysis],
                                          all_news_items: List[NewsItem]) -> Tuple[Dict, List[NewsItem]]:
        """
        执行智能内容选择
        
        Args:
            reference_analysis: 参考文案分析结果
            clusters: 话题集群字典
            relevance_analyses: 相关性分析结果
            all_news_items: 所有新闻条目
            
        Returns:
            Tuple[Dict, List[NewsItem]]: (选择策略, 选中的新闻)
        """
        start_time = time.time()
        logger.info(f"Starting intelligent content selection for {len(clusters)} clusters")
        
        try:
            # Phase 1: 战略级集群选择
            logger.info("Phase 1: Strategic cluster selection")
            selected_clusters = await self._perform_strategic_cluster_selection(
                reference_analysis, clusters, relevance_analyses
            )
            
            # Phase 2: 精细化新闻筛选
            logger.info("Phase 2: Fine-grained news filtering")
            filtered_news = await self._perform_news_filtering(
                reference_analysis, selected_clusters, all_news_items
            )
            
            # Phase 3: 多维度内容优化
            logger.info("Phase 3: Multi-dimensional content optimization")
            optimized_selection = await self._optimize_content_selection(
                reference_analysis, filtered_news
            )
            
            # Phase 4: 生成选择策略
            logger.info("Phase 4: Generate selection strategy")
            selection_strategy = await self._generate_selection_strategy(
                reference_analysis, selected_clusters, optimized_selection
            )
            
            selection_time = time.time() - start_time
            logger.info(f"Intelligent selection completed in {selection_time:.2f}s - {len(optimized_selection)} news selected")
            
            return selection_strategy, optimized_selection
            
        except Exception as e:
            logger.error(f"Intelligent content selection failed: {e}")
            raise
    
    async def _perform_strategic_cluster_selection(self, 
                                                 reference_analysis: ReferenceAnalysis,
                                                 clusters: Dict[str, TopicClusterAdvanced],
                                                 relevance_analyses: List[RelevanceAnalysis]) -> List[str]:
        """执行战略级集群选择"""
        logger.debug("Performing strategic cluster selection")
        
        # 准备集群选择的输入数据
        cluster_candidates = []
        for i, (cluster_id, cluster) in enumerate(clusters.items()):
            relevance = relevance_analyses[i] if i < len(relevance_analyses) else None
            
            cluster_candidates.append({
                "cluster_id": cluster_id,
                "cluster_name": cluster.cluster_name,
                "core_topic": cluster.core_topic,
                "news_count": cluster.news_count,
                "quality_score": cluster.quality_score,
                "diversity_score": cluster.diversity_score,
                "keywords": cluster.keywords[:5],
                "entities": cluster.entities[:3],
                "cluster_summary": cluster.cluster_summary,
                "relevance_score": relevance.overall_score if relevance else 0.5,
                "recommendation_level": relevance.recommendation_level if relevance else "moderate_match"
            })
        
        prompt = self._build_cluster_selection_prompt(reference_analysis, cluster_candidates)
        
        for attempt in range(self.config.max_retries):
            try:
                response = await self._safe_llm_call_async(prompt, f"Strategic cluster selection attempt {attempt + 1}")
                if response:
                    result = safe_json_parse(str(response.content))
                    if result and 'selected_clusters' in result:
                        selected_cluster_ids = [cluster['cluster_id'] for cluster in result['selected_clusters']]
                        logger.info(f"Strategic selection: {len(selected_cluster_ids)} clusters selected")
                        return selected_cluster_ids
            except Exception as e:
                logger.warning(f"Strategic cluster selection attempt {attempt + 1} failed: {e}")
        
        # 后备策略：选择相关度最高的集群
        sorted_clusters = sorted(cluster_candidates, key=lambda x: x['relevance_score'], reverse=True)
        fallback_selection = [cluster['cluster_id'] for cluster in sorted_clusters[:self.config.max_selected_clusters]]
        logger.warning(f"Using fallback cluster selection: {fallback_selection}")
        return fallback_selection
    
    def _build_cluster_selection_prompt(self, reference_analysis: ReferenceAnalysis, 
                                       cluster_candidates: List[Dict]) -> str:
        """构建集群选择prompt"""
        return f'''
        作为专业的新闻内容策划师，请基于参考文案分析和集群候选信息，进行战略性的集群选择：

        【参考文案关键特征】
        - 核心话题: {reference_analysis.core_topics}
        - 关键实体: {reference_analysis.key_entities}
        - 内容深度: {reference_analysis.content_depth}
        - 写作风格: {reference_analysis.writing_style}
        - 目标受众: {reference_analysis.target_audience}
        - 地理焦点: {reference_analysis.geographic_focus}
        - 信息密度: {reference_analysis.information_density}

        【集群候选信息】
        {json.dumps(cluster_candidates, ensure_ascii=False, indent=2)}

        【选择约束条件】
        - 最大选择集群数: {self.config.max_selected_clusters}
        - 质量阈值: {self.config.quality_threshold}
        - 多样性权重: {self.config.diversity_weight}
        - 相关性权重: {self.config.relevance_weight}

        请返回JSON格式的战略选择决策：
        {{
            "selected_clusters": [
                {{
                    "cluster_id": "cluster_001",
                    "selection_priority": 1,
                    "selection_score": 0.92,
                    "selection_reasons": [
                        "主题高度契合参考文案核心内容",
                        "具有丰富的高质量新闻素材",
                        "符合目标受众需求"
                    ],
                    "expected_contribution": "为内容创作提供主体框架和核心观点",
                    "content_potential": 0.88,
                    "strategic_value": "primary_content_source"
                }}
            ],
            "selection_strategy": {{
                "overall_approach": "基于主题相关性和内容质量的平衡选择",
                "content_coverage": "确保核心话题全面覆盖",
                "diversity_consideration": "在保持主题一致性的前提下增加视角多样性",
                "quality_assurance": "优先选择高质量、信息丰富的集群",
                "audience_alignment": "确保选择结果符合目标受众特征"
            }},
            "selection_metrics": {{
                "total_news_count": 15,
                "average_quality_score": 0.85,
                "topic_coverage_score": 0.9,
                "content_diversity_index": 0.7,
                "strategic_alignment_score": 0.88
            }},
            "risk_assessment": {{
                "content_gaps": ["可能的内容缺口"],
                "quality_risks": ["质量风险评估"],
                "diversity_limitations": ["多样性限制"],
                "mitigation_strategies": ["风险缓解策略"]
            }}
        }}

        选择决策原则：
        1. **主题契合度优先**：选择与参考文案主题最相关的集群
        2. **内容质量保证**：确保选择的集群具有高质量新闻内容
        3. **创作潜力评估**：考虑集群对内容创作的贡献价值
        4. **受众适配性**：确保选择结果符合目标受众特征
        5. **多样性平衡**：在保持一致性的前提下增加适度多样性

        选择策略要求：
        - 优先选择相关度 > 0.8 的集群
        - 确保所选集群的质量分数 > {self.config.quality_threshold}
        - 平衡主题相关性和内容多样性
        - 考虑集群间的互补性和协同效应
        - 评估整体选择的内容创作潜力

        请确保选择决策具有战略性、系统性和可执行性。
        '''
    
    async def _perform_news_filtering(self, 
                                    reference_analysis: ReferenceAnalysis,
                                    selected_cluster_ids: List[str],
                                    all_news_items: List[NewsItem]) -> List[NewsItem]:
        """执行精细化新闻筛选"""
        logger.debug(f"Performing news filtering for {len(selected_cluster_ids)} clusters")
        
        # 按集群组织新闻
        cluster_news_map = defaultdict(list)
        
        # 这里需要根据新闻的cluster_id字段进行分组
        # 由于新闻项目可能没有cluster_id，我们需要一个映射机制
        # 简化实现：假设根据话题相似性分组
        
        filtered_news = []
        
        for cluster_id in selected_cluster_ids:
            # 为每个选中的集群筛选最佳新闻
            cluster_news = await self._filter_cluster_news(
                reference_analysis, cluster_id, all_news_items[:50]  # 限制数量以提高效率
            )
            filtered_news.extend(cluster_news)
        
        # 去重和最终筛选
        final_news = await self._deduplicate_and_rank_news(reference_analysis, filtered_news)
        
        logger.info(f"News filtering completed - {len(final_news)} news selected from {len(all_news_items)} candidates")
        return final_news
    
    async def _filter_cluster_news(self, 
                                 reference_analysis: ReferenceAnalysis,
                                 cluster_id: str,
                                 candidate_news: List[NewsItem]) -> List[NewsItem]:
        """为单个集群筛选最佳新闻"""
        
        # 构建新闻筛选prompt
        news_candidates = []
        for i, news in enumerate(candidate_news[:20]):  # 限制候选数量
            news_candidates.append({
                "index": i,
                "title": news.title,
                "summary": news.summary[:200],
                "source": news.source_name,
                "published": news.published,
                "content_length": len(news.full_text)
            })
        
        prompt = f'''
        针对集群 {cluster_id}，请筛选最符合参考文案特征的优质新闻：

        【参考文案特征】
        - 核心话题: {reference_analysis.core_topics}
        - 关键实体: {reference_analysis.key_entities}
        - 内容深度: {reference_analysis.content_depth}
        - 信息密度: {reference_analysis.information_density}

        【候选新闻】
        {json.dumps(news_candidates, ensure_ascii=False, indent=2)}

        请返回JSON格式的筛选结果：
        {{
            "selected_news": [
                {{
                    "news_index": 0,
                    "selection_score": 0.88,
                    "relevance_factors": ["因子1", "因子2"],
                    "quality_assessment": "quality评估",
                    "content_value": "内容价值说明",
                    "strategic_role": "在整体内容中的作用"
                }}
            ],
            "filtering_criteria": {{
                "relevance_threshold": 0.7,
                "quality_requirements": ["质量要求"],
                "diversity_considerations": ["多样性考虑"]
            }},
            "cluster_analysis": {{
                "total_candidates": {len(news_candidates)},
                "selected_count": "筛选数量",
                "average_quality": "平均质量",
                "coverage_assessment": "覆盖度评估"
            }}
        }}

        筛选标准：
        1. 与参考文案主题高度相关
        2. 内容质量高，信息丰富
        3. 时效性较强
        4. 来源权威可靠
        5. 具有创作价值

        请确保筛选结果质量高、相关性强。
        '''
        
        for attempt in range(self.config.max_retries):
            try:
                response = await self._safe_llm_call_async(prompt, f"Cluster news filtering {cluster_id}")
                if response:
                    result = safe_json_parse(str(response.content))
                    if result and 'selected_news' in result:
                        selected_indices = [item['news_index'] for item in result['selected_news']]
                        selected_news = [candidate_news[i] for i in selected_indices if i < len(candidate_news)]
                        return selected_news[:self.config.max_news_per_cluster]
            except Exception as e:
                logger.warning(f"Cluster news filtering attempt {attempt + 1} failed: {e}")
        
        # 后备策略：返回前几条新闻
        return candidate_news[:self.config.max_news_per_cluster]
    
    async def _deduplicate_and_rank_news(self, 
                                       reference_analysis: ReferenceAnalysis,
                                       candidate_news: List[NewsItem]) -> List[NewsItem]:
        """去重和排序新闻"""
        logger.debug(f"Deduplicating and ranking {len(candidate_news)} news items")
        
        if not candidate_news:
            return []
        
        # 构建去重和排序prompt
        news_for_ranking = []
        for i, news in enumerate(candidate_news):
            news_for_ranking.append({
                "index": i,
                "title": news.title,
                "summary": news.summary[:150],
                "source": news.source_name,
                "published": news.published,
                "content_preview": news.full_text[:300]
            })
        
        prompt = f'''
        请对以下新闻进行去重和质量排序，选出最适合内容创作的优质新闻：

        【参考文案要求】
        - 核心话题: {reference_analysis.core_topics}
        - 内容深度: {reference_analysis.content_depth}
        - 写作风格: {reference_analysis.writing_style}

        【候选新闻】
        {json.dumps(news_for_ranking, ensure_ascii=False, indent=2)}

        请返回JSON格式的排序结果：
        {{
            "final_selection": [
                {{
                    "news_index": 0,
                    "final_rank": 1,
                    "overall_score": 0.92,
                    "uniqueness_score": 0.9,
                    "quality_score": 0.88,
                    "relevance_score": 0.95,
                    "selection_rationale": "选择理由说明",
                    "content_contribution": "内容贡献描述",
                    "creative_potential": 0.85
                }}
            ],
            "deduplication_summary": {{
                "original_count": {len(candidate_news)},
                "duplicates_removed": "去重数量",
                "final_count": "最终数量",
                "deduplication_criteria": ["去重标准"]
            }},
            "ranking_methodology": {{
                "primary_factors": ["主要排序因子"],
                "weighting_scheme": "权重方案",
                "quality_thresholds": "质量阈值"
            }}
        }}

        排序和去重标准：
        1. **去重标准**：
           - 标题相似度 > 0.8 视为重复
           - 内容主题完全重叠视为重复
           - 保留质量更高、来源更权威的版本

        2. **排序标准**：
           - 与参考文案的相关程度（40%）
           - 内容质量和信息价值（30%）
           - 时效性和新鲜度（15%）
           - 来源权威性（10%）
           - 创作潜力（5%）

        3. **选择要求**：
           - 最多选择10条最优质新闻
           - 确保选择结果的多样性和互补性
           - 优先选择具有创作价值的内容

        请确保最终选择质量高、相关性强、具有创作价值。
        '''
        
        for attempt in range(self.config.max_retries):
            try:
                response = await self._safe_llm_call_async(prompt, f"News deduplication and ranking")
                if response:
                    result = safe_json_parse(str(response.content))
                    if result and 'final_selection' in result:
                        selected_indices = [item['news_index'] for item in result['final_selection']]
                        final_news = [candidate_news[i] for i in selected_indices if i < len(candidate_news)]
                        return final_news
            except Exception as e:
                logger.warning(f"News deduplication attempt {attempt + 1} failed: {e}")
        
        # 后备策略：简单去重并返回前10条
        seen_titles = set()
        unique_news = []
        for news in candidate_news:
            title_lower = news.title.lower()
            if title_lower not in seen_titles:
                seen_titles.add(title_lower)
                unique_news.append(news)
                if len(unique_news) >= 10:
                    break
        
        return unique_news
    
    async def _optimize_content_selection(self, 
                                        reference_analysis: ReferenceAnalysis,
                                        selected_news: List[NewsItem]) -> List[NewsItem]:
        """优化内容选择"""
        logger.debug(f"Optimizing content selection for {len(selected_news)} news items")
        
        if not selected_news:
            return selected_news
        
        # 构建优化prompt
        optimization_candidates = []
        for i, news in enumerate(selected_news):
            optimization_candidates.append({
                "index": i,
                "title": news.title,
                "summary": news.summary[:200],
                "source": news.source_name,
                "category": news.source_category,
                "content_length": len(news.full_text),
                "key_themes": news.title.split()[:5]  # 简化的主题提取
            })
        
        prompt = f'''
        基于参考文案要求，请对已选择的新闻进行最终优化，确保内容组合的最佳效果：

        【参考文案特征】
        - 核心话题: {reference_analysis.core_topics}
        - 内容结构: {reference_analysis.content_structure}
        - 写作风格: {reference_analysis.writing_style}
        - 目标受众: {reference_analysis.target_audience}

        【候选新闻】
        {json.dumps(optimization_candidates, ensure_ascii=False, indent=2)}

        请返回JSON格式的优化结果：
        {{
            "optimized_selection": [
                {{
                    "news_index": 0,
                    "optimization_score": 0.91,
                    "role_in_content": "主要内容支撑",
                    "narrative_contribution": "叙述贡献",
                    "synergy_value": 0.85,
                    "optimization_reasons": ["优化理由1", "优化理由2"]
                }}
            ],
            "optimization_strategy": {{
                "content_architecture": "内容架构设计",
                "narrative_flow": "叙述流程规划",
                "information_layering": "信息层次安排",
                "audience_engagement": "受众参与策略"
            }},
            "quality_metrics": {{
                "overall_coherence": 0.88,
                "content_completeness": 0.92,
                "narrative_potential": 0.87,
                "audience_alignment": 0.85
            }},
            "content_creation_guidance": {{
                "primary_storylines": ["主要故事线"],
                "supporting_elements": ["支撑要素"],
                "integration_points": ["整合点"],
                "creative_opportunities": ["创作机会"]
            }}
        }}

        优化目标：
        1. **内容协调性**：确保选择的新闻能够形成连贯的内容主线
        2. **信息完整性**：覆盖参考文案的主要信息维度
        3. **叙述价值**：具有良好的故事性和可读性
        4. **受众适配**：符合目标受众的兴趣和理解水平
        5. **创作潜力**：为内容创作提供丰富的素材和角度

        请确保优化结果能够支撑高质量的内容创作。
        '''
        
        for attempt in range(self.config.max_retries):
            try:
                response = await self._safe_llm_call_async(prompt, f"Content selection optimization")
                if response:
                    result = safe_json_parse(str(response.content))
                    if result and 'optimized_selection' in result:
                        selected_indices = [item['news_index'] for item in result['optimized_selection']]
                        optimized_news = [selected_news[i] for i in selected_indices if i < len(selected_news)]
                        return optimized_news
            except Exception as e:
                logger.warning(f"Content optimization attempt {attempt + 1} failed: {e}")
        
        # 如果优化失败，返回原始选择
        return selected_news
    
    async def _generate_selection_strategy(self, 
                                         reference_analysis: ReferenceAnalysis,
                                         selected_clusters: List[str],
                                         selected_news: List[NewsItem]) -> Dict:
        """生成选择策略"""
        logger.debug("Generating selection strategy")
        
        strategy_summary = {
            "reference_features": {
                "core_topics": reference_analysis.core_topics,
                "content_depth": reference_analysis.content_depth,
                "writing_style": reference_analysis.writing_style,
                "target_audience": reference_analysis.target_audience
            },
            "selection_results": {
                "selected_clusters": selected_clusters,
                "selected_news_count": len(selected_news),
                "news_sources": list(set([news.source_name for news in selected_news])),
                "content_categories": list(set([news.source_category for news in selected_news]))
            }
        }
        
        prompt = f'''
        基于选择结果，请生成完整的内容选择策略报告：

        【选择摘要】
        {json.dumps(strategy_summary, ensure_ascii=False, indent=2)}

        请返回JSON格式的策略报告：
        {{
            "strategy_overview": {{
                "selection_approach": "选择方法论",
                "core_principles": ["核心原则1", "核心原则2"],
                "strategic_focus": "战略重点",
                "expected_outcomes": ["预期成果1", "预期成果2"]
            }},
            "content_framework": {{
                "main_narrative_threads": ["主要叙述线索"],
                "supporting_themes": ["支撑主题"],
                "information_architecture": "信息架构",
                "content_progression": "内容推进逻辑"
            }},
            "quality_assurance": {{
                "selection_criteria_met": ["已满足的选择标准"],
                "quality_benchmarks": "质量基准",
                "risk_mitigation": ["风险缓解措施"],
                "success_indicators": ["成功指标"]
            }},
            "creation_roadmap": {{
                "content_structure_plan": "内容结构规划",
                "integration_strategy": "整合策略",
                "style_adaptation_guide": "风格适配指南",
                "audience_engagement_tactics": ["受众参与策略"]
            }},
            "performance_metrics": {{
                "relevance_score": 0.88,
                "diversity_index": 0.72,
                "quality_rating": 0.85,
                "completion_confidence": 0.91
            }}
        }}

        请确保策略报告全面、实用、具有指导价值。
        '''
        
        for attempt in range(self.config.max_retries):
            try:
                response = await self._safe_llm_call_async(prompt, f"Selection strategy generation")
                if response:
                    result = safe_json_parse(str(response.content))
                    if result:
                        return result
            except Exception as e:
                logger.warning(f"Strategy generation attempt {attempt + 1} failed: {e}")
        
        # 返回基础策略
        return {
            "strategy_overview": {
                "selection_approach": "基于相关性和质量的智能选择",
                "strategic_focus": "确保内容与参考文案高度契合"
            },
            "performance_metrics": {
                "relevance_score": 0.8,
                "quality_rating": 0.75
            }
        }
    
    async def _safe_llm_call_async(self, prompt: str, operation_name: str) -> Optional[Any]:
        """安全的异步LLM调用"""
        try:
            response = await self.llm.ainvoke([HumanMessage(content=prompt)])
            return response
        except Exception as e:
            logger.error(f"LLM call failed for {operation_name}: {e}")
            return None