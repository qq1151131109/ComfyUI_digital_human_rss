#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
LLM-Driven Topic Clustering Engine
LLM驱动的话题聚类引擎 - 完全基于LLM的智能聚类，无规则驱动
"""
import json
import uuid
import time
from typing import Dict, List, Optional, Tuple, Any
from dataclasses import dataclass
from collections import defaultdict

from langchain_core.messages import HumanMessage
from core.logger.logger_config import get_logger
from core.models.smart_workflow_state import NewsItem
from core.models.content_models import ExtractedTopic, TopicClusterAdvanced
from core.utils.utils import safe_json_parse

logger = get_logger("topic_clustering")


@dataclass
class ClusteringConfig:
    """聚类配置"""
    min_cluster_size: int = 2
    max_cluster_size: int = 15
    target_cluster_count: int = 10
    similarity_threshold: float = 0.7
    batch_size: int = 20
    max_retries: int = 3


class TopicClusteringEngine:
    """LLM驱动的话题聚类引擎"""
    
    def __init__(self, llm_instance, config: Optional[ClusteringConfig] = None):
        """
        初始化话题聚类引擎
        
        Args:
            llm_instance: LLM实例
            config: 聚类配置
        """
        self.llm = llm_instance
        self.config = config or ClusteringConfig()
        self.execution_id = str(uuid.uuid4())
        
        logger.info(f"TopicClusteringEngine initialized - ID: {self.execution_id}")
    
    async def perform_comprehensive_clustering(self, news_items: List[NewsItem]) -> Tuple[Dict[str, TopicClusterAdvanced], Dict]:
        """
        执行全面的话题聚类分析
        
        Args:
            news_items: 新闻条目列表
            
        Returns:
            Tuple[Dict[str, TopicClusterAdvanced], Dict]: (话题集群字典, 聚类元数据)
        """
        start_time = time.time()
        logger.info(f"Starting comprehensive topic clustering - {len(news_items)} news items")
        
        try:
            # Phase 1: 为每条新闻提取话题特征
            logger.info("Phase 1: Extracting topic features")
            extracted_topics = await self._extract_topic_features_batch(news_items)
            
            # Phase 2: LLM驱动的相似性分析和聚类
            logger.info("Phase 2: LLM-driven similarity analysis")
            similarity_matrix = await self._compute_llm_similarity_matrix(news_items, extracted_topics)
            
            # Phase 3: 智能聚类决策
            logger.info("Phase 3: Intelligent clustering decisions")
            cluster_assignments = await self._make_clustering_decisions(news_items, extracted_topics, similarity_matrix)
            
            # Phase 4: 构建高级集群对象
            logger.info("Phase 4: Building advanced cluster objects")
            advanced_clusters = await self._build_advanced_clusters(news_items, extracted_topics, cluster_assignments)
            
            # Phase 5: 集群质量评估和优化
            logger.info("Phase 5: Cluster quality assessment")
            optimized_clusters = await self._optimize_cluster_quality(advanced_clusters)
            
            # 生成聚类元数据
            clustering_metadata = self._generate_clustering_metadata(
                news_items, optimized_clusters, start_time
            )
            
            logger.info(f"Comprehensive clustering completed - {len(optimized_clusters)} clusters in {time.time() - start_time:.2f}s")
            return optimized_clusters, clustering_metadata
            
        except Exception as e:
            logger.error(f"Comprehensive clustering failed: {e}")
            raise
    
    async def _extract_topic_features_batch(self, news_items: List[NewsItem]) -> List[ExtractedTopic]:
        """
        批量提取新闻的话题特征
        
        Args:
            news_items: 新闻条目列表
            
        Returns:
            List[ExtractedTopic]: 提取的话题特征列表
        """
        extracted_topics = []
        batch_size = self.config.batch_size
        
        for i in range(0, len(news_items), batch_size):
            batch = news_items[i:i+batch_size]
            logger.debug(f"Processing batch {i//batch_size + 1}/{(len(news_items) + batch_size - 1)//batch_size}")
            
            batch_topics = await self._extract_single_batch_topics(batch, i)
            extracted_topics.extend(batch_topics)
            
            # 避免过快请求
            if i + batch_size < len(news_items):
                time.sleep(1)
        
        logger.info(f"Extracted topics for {len(extracted_topics)} news items")
        return extracted_topics
    
    async def _extract_single_batch_topics(self, news_batch: List[NewsItem], batch_offset: int) -> List[ExtractedTopic]:
        """
        为单个批次提取话题特征
        
        Args:
            news_batch: 新闻批次
            batch_offset: 批次偏移量
            
        Returns:
            List[ExtractedTopic]: 话题特征列表
        """
        # 构建批量话题提取prompt
        prompt = self._build_batch_topic_extraction_prompt(news_batch)
        
        for attempt in range(self.config.max_retries):
            try:
                response = await self._safe_llm_call_async(prompt, f"Batch topic extraction {batch_offset//self.config.batch_size + 1}")
                
                if not response:
                    continue
                
                result = safe_json_parse(str(response.content))
                if not result or 'topics' not in result:
                    continue
                
                # 解析结果并创建ExtractedTopic对象
                extracted_topics = []
                topics_data = result['topics']
                
                for j, topic_data in enumerate(topics_data):
                    if j >= len(news_batch):
                        break
                    
                    try:
                        extracted_topic = ExtractedTopic(
                            main_topic=topic_data.get('main_topic', 'Unknown'),
                            keywords=topic_data.get('keywords', []),
                            sub_topics=topic_data.get('sub_topics', []),
                            geographic_scope=topic_data.get('geographic_scope', 'regional'),
                            topic_category=topic_data.get('topic_category', 'general'),
                            entities=topic_data.get('entities', []),
                            temporal_context=topic_data.get('temporal_context', 'current'),
                            urgency_level=topic_data.get('urgency_level', 'medium'),
                            complexity_score=min(1.0, max(0.0, float(topic_data.get('complexity_score', 0.5))))
                        )
                        extracted_topics.append(extracted_topic)
                        
                    except Exception as e:
                        logger.warning(f"Error creating ExtractedTopic for item {j}: {e}")
                        # 创建默认话题
                        extracted_topics.append(ExtractedTopic(
                            main_topic=news_batch[j].title[:50] if j < len(news_batch) else "Unknown",
                            keywords=[],
                            topic_category='general'
                        ))
                
                return extracted_topics
                
            except Exception as e:
                logger.warning(f"Batch topic extraction attempt {attempt + 1} failed: {e}")
                if attempt == self.config.max_retries - 1:
                    # 创建默认话题作为后备
                    return [
                        ExtractedTopic(
                            main_topic=news.title[:50],
                            keywords=[],
                            topic_category='general'
                        ) for news in news_batch
                    ]
        
        return []
    
    def _build_batch_topic_extraction_prompt(self, news_batch: List[NewsItem]) -> str:
        """构建批量话题提取prompt"""
        news_summaries = []
        for i, news in enumerate(news_batch):
            summary = {
                "index": i,
                "title": news.title[:100],
                "summary": news.summary[:200] if news.summary else "",
                "source": news.source_name,
                "category": news.source_category
            }
            news_summaries.append(summary)
        
        return f'''
        作为专业的新闻话题分析师，请深度分析以下新闻内容，为每条新闻提取详细的话题特征：

        新闻列表：
        {json.dumps(news_summaries, ensure_ascii=False, indent=2)}

        请返回JSON格式，为每条新闻提供详细分析：
        {{
            "topics": [
                {{
                    "main_topic": "核心话题（简洁明确，如：美国大选、AI技术发展、气候变化政策等）",
                    "keywords": ["关键词1", "关键词2", "关键词3", "关键词4", "关键词5"],
                    "sub_topics": ["子话题1", "子话题2", "子话题3"],
                    "geographic_scope": "地理范围（global/regional/national/local/cross_border）",
                    "topic_category": "话题类别（politics/economy/technology/science/health/environment/society/culture/sports/entertainment/military/education/international/domestic）",
                    "entities": ["相关实体：人物、机构、地点、品牌等"],
                    "temporal_context": "时间背景（breaking/recent/ongoing/historical/future）",
                    "urgency_level": "紧急程度（low/medium/high/critical）",
                    "complexity_score": 0.7,
                    "content_depth": "内容深度（surface/moderate/deep/expert）",
                    "emotional_tone": "情感倾向（positive/negative/neutral/mixed）",
                    "impact_scope": "影响范围（individual/community/national/global）"
                }}
            ],
            "batch_analysis": {{
                "dominant_themes": ["批次中的主导主题"],
                "geographic_distribution": "地理分布特征",
                "temporal_clustering": "时间聚集特征",
                "complexity_range": "复杂度范围",
                "analysis_confidence": 0.9
            }}
        }}

        分析要求：
        1. **深度理解**：准确识别每条新闻的核心主题和深层含义
        2. **精确分类**：使用标准化的类别和范围标签
        3. **关键词提取**：选择最具代表性和区分性的关键词
        4. **实体识别**：识别重要的人物、机构、地点等实体
        5. **上下文分析**：理解新闻的时间背景和紧急程度
        6. **复杂度评估**：评估新闻内容的复杂程度（0.0-1.0）
        7. **批次洞察**：分析整个批次的主题分布和特征
        8. **确保数组长度**：topics数组长度必须与输入新闻数量完全一致

        请确保分析准确、全面，为后续的智能聚类提供高质量的特征数据。
        '''
    
    async def _compute_llm_similarity_matrix(self, news_items: List[NewsItem], extracted_topics: List[ExtractedTopic]) -> List[List[float]]:
        """
        使用LLM计算新闻间的相似性矩阵
        
        Args:
            news_items: 新闻条目列表
            extracted_topics: 提取的话题特征
            
        Returns:
            List[List[float]]: 相似性矩阵
        """
        n = len(news_items)
        similarity_matrix = [[0.0 for _ in range(n)] for _ in range(n)]
        
        # 分批计算相似性，避免单次prompt过长
        batch_size = 10
        total_comparisons = n * (n - 1) // 2
        completed_comparisons = 0
        
        logger.info(f"Computing similarity matrix for {n} items - {total_comparisons} comparisons")
        
        for i in range(0, n, batch_size):
            for j in range(i, n, batch_size):
                # 计算当前批次的相似性
                batch_similarities = await self._compute_similarity_batch(
                    news_items, extracted_topics, i, j, min(i + batch_size, n), min(j + batch_size, n)
                )
                
                # 更新相似性矩阵
                for local_i, global_i in enumerate(range(i, min(i + batch_size, n))):
                    for local_j, global_j in enumerate(range(j, min(j + batch_size, n))):
                        if global_i != global_j:
                            similarity = batch_similarities.get(f"{local_i}_{local_j}", 0.5)
                            similarity_matrix[global_i][global_j] = similarity
                            similarity_matrix[global_j][global_i] = similarity  # 对称矩阵
                            completed_comparisons += 1
                        else:
                            similarity_matrix[global_i][global_j] = 1.0  # 自己和自己完全相似
                
                logger.debug(f"Similarity computation progress: {completed_comparisons}/{total_comparisons}")
                time.sleep(0.5)  # 避免过快请求
        
        logger.info("Similarity matrix computation completed")
        return similarity_matrix
    
    async def _compute_similarity_batch(self, news_items: List[NewsItem], extracted_topics: List[ExtractedTopic], 
                                       i_start: int, j_start: int, i_end: int, j_end: int) -> Dict[str, float]:
        """
        计算一个批次的相似性
        
        Args:
            news_items: 新闻条目列表
            extracted_topics: 提取的话题特征
            i_start, j_start, i_end, j_end: 批次范围
            
        Returns:
            Dict[str, float]: 相似性结果字典
        """
        # 构建批次比较prompt
        comparisons = []
        for i in range(i_start, i_end):
            for j in range(j_start, j_end):
                if i != j:
                    comparisons.append({
                        "pair_id": f"{i - i_start}_{j - j_start}",
                        "news_1": {
                            "title": news_items[i].title[:100],
                            "topic": extracted_topics[i].main_topic,
                            "keywords": extracted_topics[i].keywords[:5],
                            "category": extracted_topics[i].topic_category,
                            "entities": extracted_topics[i].entities[:3]
                        },
                        "news_2": {
                            "title": news_items[j].title[:100],
                            "topic": extracted_topics[j].main_topic,
                            "keywords": extracted_topics[j].keywords[:5],
                            "category": extracted_topics[j].topic_category,
                            "entities": extracted_topics[j].entities[:3]
                        }
                    })
        
        if not comparisons:
            return {}
        
        prompt = self._build_similarity_analysis_prompt(comparisons)
        
        for attempt in range(self.config.max_retries):
            try:
                response = await self._safe_llm_call_async(prompt, f"Similarity batch {i_start}-{j_start}")
                
                if not response:
                    continue
                
                result = safe_json_parse(str(response.content))
                if not result or 'similarities' not in result:
                    continue
                
                similarities = {}
                for sim_data in result['similarities']:
                    pair_id = sim_data.get('pair_id', '')
                    similarity_score = float(sim_data.get('similarity_score', 0.5))
                    similarities[pair_id] = max(0.0, min(1.0, similarity_score))
                
                return similarities
                
            except Exception as e:
                logger.warning(f"Similarity batch computation attempt {attempt + 1} failed: {e}")
        
        # 返回默认相似性
        return {comp["pair_id"]: 0.5 for comp in comparisons}
    
    def _build_similarity_analysis_prompt(self, comparisons: List[Dict]) -> str:
        """构建相似性分析prompt"""
        return f'''
        作为专业的新闻相似性分析师，请分析以下新闻对的相似程度：

        新闻对比列表：
        {json.dumps(comparisons, ensure_ascii=False, indent=2)}

        请返回JSON格式的相似性分析：
        {{
            "similarities": [
                {{
                    "pair_id": "0_1",
                    "similarity_score": 0.85,
                    "similarity_factors": [
                        "主题高度相关",
                        "涉及相同实体",
                        "地理范围重叠"
                    ],
                    "difference_factors": [
                        "报道角度不同",
                        "时间点略有差异"
                    ],
                    "topic_overlap": 0.9,
                    "entity_overlap": 0.8,
                    "keyword_overlap": 0.7,
                    "category_match": true,
                    "clustering_recommendation": "should_cluster"
                }}
            ],
            "analysis_summary": {{
                "high_similarity_pairs": 3,
                "medium_similarity_pairs": 2,
                "low_similarity_pairs": 1,
                "clustering_suggestions": ["建议聚类的原因"],
                "analysis_confidence": 0.9
            }}
        }}

        相似性评估标准：
        1. **主题相似性**（权重40%）：核心主题是否相同或相关
        2. **实体重叠**（权重25%）：涉及的人物、机构、地点是否相同
        3. **关键词匹配**（权重20%）：关键词的重叠程度
        4. **分类一致性**（权重10%）：话题类别是否匹配
        5. **时空背景**（权重5%）：时间和地理背景的相关性

        评分标准：
        - 0.9-1.0：极高相似（几乎相同的事件或话题）
        - 0.7-0.9：高相似（密切相关的话题）
        - 0.5-0.7：中等相似（有一定关联性）
        - 0.3-0.5：低相似（弱关联性）
        - 0.0-0.3：无相似性（完全不相关）

        聚类建议：
        - "should_cluster"：强烈建议聚类
        - "might_cluster"：可以考虑聚类
        - "should_not_cluster"：不建议聚类

        请确保分析客观准确，为智能聚类提供可靠依据。
        '''
    
    async def _make_clustering_decisions(self, news_items: List[NewsItem], extracted_topics: List[ExtractedTopic], 
                                       similarity_matrix: List[List[float]]) -> Dict[int, str]:
        """
        基于相似性矩阵做出聚类决策
        
        Args:
            news_items: 新闻条目列表
            extracted_topics: 提取的话题特征
            similarity_matrix: 相似性矩阵
            
        Returns:
            Dict[int, str]: 新闻索引到集群ID的映射
        """
        logger.info("Making intelligent clustering decisions")
        
        # 准备聚类决策的输入数据
        clustering_input = {
            "news_count": len(news_items),
            "similarity_matrix": similarity_matrix,
            "news_features": [
                {
                    "index": i,
                    "title": news_items[i].title[:80],
                    "main_topic": extracted_topics[i].main_topic,
                    "category": extracted_topics[i].topic_category,
                    "keywords": extracted_topics[i].keywords[:3],
                    "complexity": extracted_topics[i].complexity_score
                } for i in range(len(news_items))
            ],
            "clustering_config": {
                "target_cluster_count": self.config.target_cluster_count,
                "min_cluster_size": self.config.min_cluster_size,
                "max_cluster_size": self.config.max_cluster_size,
                "similarity_threshold": self.config.similarity_threshold
            }
        }
        
        prompt = self._build_clustering_decision_prompt(clustering_input)
        
        for attempt in range(self.config.max_retries):
            try:
                response = await self._safe_llm_call_async(prompt, "Clustering decisions")
                
                if not response:
                    continue
                
                result = safe_json_parse(str(response.content))
                if not result or 'cluster_assignments' not in result:
                    continue
                
                # 解析聚类结果
                cluster_assignments = {}
                for assignment in result['cluster_assignments']:
                    news_index = assignment.get('news_index')
                    cluster_id = assignment.get('cluster_id')
                    if news_index is not None and cluster_id:
                        cluster_assignments[news_index] = cluster_id
                
                # 验证聚类结果的合理性
                if self._validate_clustering_result(cluster_assignments, len(news_items)):
                    logger.info(f"Clustering decisions completed - {len(set(cluster_assignments.values()))} clusters")
                    return cluster_assignments
                else:
                    logger.warning(f"Clustering result validation failed, attempt {attempt + 1}")
                    
            except Exception as e:
                logger.warning(f"Clustering decision attempt {attempt + 1} failed: {e}")
        
        # 后备聚类策略：基于相似性阈值的简单聚类
        logger.warning("Using fallback clustering strategy")
        return self._fallback_clustering(similarity_matrix)
    
    def _build_clustering_decision_prompt(self, clustering_input: Dict) -> str:
        """构建聚类决策prompt"""
        return f'''
        作为专业的新闻话题聚类专家，请基于相似性分析结果对新闻进行智能聚类：

        聚类输入数据：
        - 新闻总数：{clustering_input["news_count"]}
        - 目标集群数：{clustering_input["clustering_config"]["target_cluster_count"]}
        - 最小集群大小：{clustering_input["clustering_config"]["min_cluster_size"]}
        - 最大集群大小：{clustering_input["clustering_config"]["max_cluster_size"]}
        - 相似性阈值：{clustering_input["clustering_config"]["similarity_threshold"]}

        新闻特征摘要：
        {json.dumps(clustering_input["news_features"], ensure_ascii=False, indent=2)}

        相似性矩阵（截取前5x5作为示例）：
        {json.dumps(clustering_input["similarity_matrix"][:5], ensure_ascii=False)}

        请返回JSON格式的聚类决策：
        {{
            "cluster_assignments": [
                {{
                    "news_index": 0,
                    "cluster_id": "cluster_001",
                    "cluster_name": "美国政治动态",
                    "assignment_confidence": 0.9,
                    "assignment_reasons": ["主题高度相关", "实体重叠显著"]
                }}
            ],
            "clustering_summary": {{
                "total_clusters": 8,
                "largest_cluster_size": 5,
                "smallest_cluster_size": 2,
                "average_cluster_size": 3.2,
                "singleton_clusters": 0,
                "clustering_quality_score": 0.85
            }},
            "cluster_descriptions": {{
                "cluster_001": {{
                    "name": "美国政治动态",
                    "core_theme": "美国政治事件和政策变化",
                    "key_entities": ["拜登", "特朗普", "国会"],
                    "geographic_focus": ["美国"],
                    "predicted_news_count": 4
                }}
            }},
            "clustering_strategy": "基于主题相似性和实体关联的分层聚类",
            "quality_metrics": {{
                "cohesion_score": 0.8,
                "separation_score": 0.9,
                "silhouette_score": 0.75
            }}
        }}

        聚类决策原则：
        1. **主题一致性**：同一集群内的新闻应围绕相同或密切相关的主题
        2. **实体关联性**：涉及相同关键实体的新闻优先聚类
        3. **时空相关性**：时间和地理背景相关的新闻适合聚类
        4. **规模控制**：严格遵守集群大小限制
        5. **质量优先**：宁可创建少量高质量集群，也不要强行聚类不相关内容

        聚类质量要求：
        - 集群内相似性 > 0.7
        - 集群间差异性 > 0.6
        - 避免单例集群（除非内容确实独特）
        - 平衡集群规模分布

        请确保每个新闻都有明确的集群分配，集群命名简洁明确，体现核心主题。
        '''
    
    def _validate_clustering_result(self, cluster_assignments: Dict[int, str], total_news: int) -> bool:
        """验证聚类结果的合理性"""
        if len(cluster_assignments) != total_news:
            return False
        
        cluster_sizes = defaultdict(int)
        for cluster_id in cluster_assignments.values():
            cluster_sizes[cluster_id] += 1
        
        # 检查集群大小是否合理
        for size in cluster_sizes.values():
            if size < self.config.min_cluster_size or size > self.config.max_cluster_size:
                return False
        
        return True
    
    def _fallback_clustering(self, similarity_matrix: List[List[float]]) -> Dict[int, str]:
        """后备聚类策略"""
        logger.info("Executing fallback clustering strategy")
        
        n = len(similarity_matrix)
        cluster_assignments = {}
        cluster_counter = 0
        assigned = [False] * n
        
        for i in range(n):
            if assigned[i]:
                continue
            
            # 创建新集群
            cluster_id = f"cluster_{cluster_counter:03d}"
            cluster_members = [i]
            assigned[i] = True
            
            # 寻找相似的新闻加入集群
            for j in range(i + 1, n):
                if not assigned[j] and similarity_matrix[i][j] >= self.config.similarity_threshold:
                    if len(cluster_members) < self.config.max_cluster_size:
                        cluster_members.append(j)
                        assigned[j] = True
            
            # 分配集群ID
            for member in cluster_members:
                cluster_assignments[member] = cluster_id
            
            cluster_counter += 1
        
        logger.info(f"Fallback clustering completed - {cluster_counter} clusters")
        return cluster_assignments
    
    async def _build_advanced_clusters(self, news_items: List[NewsItem], extracted_topics: List[ExtractedTopic], 
                                     cluster_assignments: Dict[int, str]) -> Dict[str, TopicClusterAdvanced]:
        """
        构建高级集群对象
        
        Args:
            news_items: 新闻条目列表
            extracted_topics: 提取的话题特征
            cluster_assignments: 聚类分配结果
            
        Returns:
            Dict[str, TopicClusterAdvanced]: 高级集群字典
        """
        logger.info("Building advanced cluster objects")
        
        # 按集群组织数据
        cluster_data = defaultdict(lambda: {
            'news_items': [],
            'topics': [],
            'indices': []
        })
        
        for news_index, cluster_id in cluster_assignments.items():
            cluster_data[cluster_id]['news_items'].append(news_items[news_index])
            cluster_data[cluster_id]['topics'].append(extracted_topics[news_index])
            cluster_data[cluster_id]['indices'].append(news_index)
        
        # 为每个集群生成高级分析
        advanced_clusters = {}
        
        for cluster_id, data in cluster_data.items():
            try:
                advanced_cluster = await self._analyze_single_cluster(
                    cluster_id, data['news_items'], data['topics']
                )
                advanced_clusters[cluster_id] = advanced_cluster
                
            except Exception as e:
                logger.error(f"Error analyzing cluster {cluster_id}: {e}")
                # 创建基础集群对象
                advanced_clusters[cluster_id] = self._create_basic_cluster(
                    cluster_id, data['news_items'], data['topics']
                )
        
        logger.info(f"Advanced cluster objects built - {len(advanced_clusters)} clusters")
        return advanced_clusters
    
    async def _analyze_single_cluster(self, cluster_id: str, news_items: List[NewsItem], 
                                    topics: List[ExtractedTopic]) -> TopicClusterAdvanced:
        """分析单个集群并创建高级对象"""
        # 构建集群分析prompt
        prompt = self._build_cluster_analysis_prompt(cluster_id, news_items, topics)
        
        response = await self._safe_llm_call_async(prompt, f"Cluster analysis {cluster_id}")
        
        if response:
            try:
                analysis_result = safe_json_parse(str(response.content))
                
                return TopicClusterAdvanced(
                    cluster_id=cluster_id,
                    cluster_name=analysis_result.get('cluster_name', f'Cluster {cluster_id}'),
                    core_topic=analysis_result.get('core_topic', ''),
                    keywords=analysis_result.get('keywords', []),
                    entities=analysis_result.get('entities', []),
                    geographic_scope=analysis_result.get('geographic_scope', []),
                    topic_categories=analysis_result.get('topic_categories', []),
                    news_count=len(news_items),
                    avg_content_length=sum(len(n.full_text) for n in news_items) / len(news_items),
                    time_span=analysis_result.get('time_span', 'recent'),
                    quality_score=analysis_result.get('quality_score', 0.7),
                    diversity_score=analysis_result.get('diversity_score', 0.5),
                    completeness_score=analysis_result.get('completeness_score', 0.8),
                    cluster_summary=analysis_result.get('cluster_summary', ''),
                    key_insights=analysis_result.get('key_insights', []),
                    trend_indicators=analysis_result.get('trend_indicators', [])
                )
                
            except Exception as e:
                logger.warning(f"Error parsing cluster analysis for {cluster_id}: {e}")
        
        # 返回基础集群
        return self._create_basic_cluster(cluster_id, news_items, topics)
    
    def _build_cluster_analysis_prompt(self, cluster_id: str, news_items: List[NewsItem], 
                                     topics: List[ExtractedTopic]) -> str:
        """构建集群分析prompt"""
        cluster_summary = {
            "cluster_id": cluster_id,
            "news_count": len(news_items),
            "news_items": [
                {
                    "title": news.title,
                    "summary": news.summary[:150],
                    "source": news.source_name,
                    "category": news.source_category
                } for news in news_items
            ],
            "extracted_topics": [
                {
                    "main_topic": topic.main_topic,
                    "keywords": topic.keywords,
                    "category": topic.topic_category,
                    "entities": topic.entities,
                    "complexity": topic.complexity_score
                } for topic in topics
            ]
        }
        
        return f'''
        作为专业的新闻集群分析师，请深度分析以下新闻集群：

        集群数据：
        {json.dumps(cluster_summary, ensure_ascii=False, indent=2)}

        请返回JSON格式的详细集群分析：
        {{
            "cluster_name": "简洁明确的集群名称",
            "core_topic": "核心主题描述",
            "keywords": ["关键词1", "关键词2", "关键词3", "关键词4", "关键词5"],
            "entities": ["重要实体1", "重要实体2", "重要实体3"],
            "geographic_scope": ["地理范围1", "地理范围2"],
            "topic_categories": ["主要类别1", "主要类别2"],
            "time_span": "时间跨度描述",
            "quality_score": 0.85,
            "diversity_score": 0.7,
            "completeness_score": 0.9,
            "cluster_summary": "集群内容摘要，描述主要新闻事件和趋势",
            "key_insights": [
                "洞察1：重要发现或趋势",
                "洞察2：关键关联性",
                "洞察3：影响分析"
            ],
            "trend_indicators": [
                "趋势指标1",
                "趋势指标2"
            ],
            "internal_coherence": 0.8,
            "external_distinctiveness": 0.85,
            "narrative_potential": 0.9
        }}

        分析要求：
        1. **核心主题识别**：准确概括集群的中心议题
        2. **关键词提炼**：选择最具代表性的关键词
        3. **实体聚合**：识别集群中的重要实体
        4. **质量评估**：
           - quality_score：内容质量和新闻价值
           - diversity_score：集群内容的多样性
           - completeness_score：信息的完整性
        5. **洞察提取**：发现集群中的重要趋势和模式
        6. **叙事潜力**：评估集群用于内容创作的潜力

        请确保分析深入、准确，为后续的内容创作提供有价值的洞察。
        '''
    
    def _create_basic_cluster(self, cluster_id: str, news_items: List[NewsItem], 
                            topics: List[ExtractedTopic]) -> TopicClusterAdvanced:
        """创建基础集群对象（后备方案）"""
        # 提取基本信息
        all_keywords = []
        all_entities = []
        all_categories = []
        
        for topic in topics:
            all_keywords.extend(topic.keywords)
            all_entities.extend(topic.entities)
            all_categories.append(topic.topic_category)
        
        # 去重并保留最常见的
        from collections import Counter
        keyword_counts = Counter(all_keywords)
        entity_counts = Counter(all_entities)
        category_counts = Counter(all_categories)
        
        return TopicClusterAdvanced(
            cluster_id=cluster_id,
            cluster_name=f"Topic Cluster {cluster_id}",
            core_topic=topics[0].main_topic if topics else "Unknown Topic",
            keywords=list(dict(keyword_counts.most_common(10)).keys()),
            entities=list(dict(entity_counts.most_common(5)).keys()),
            geographic_scope=['regional'],  # 默认值
            topic_categories=list(dict(category_counts.most_common(3)).keys()),
            news_count=len(news_items),
            avg_content_length=sum(len(n.full_text) for n in news_items) / len(news_items),
            time_span='recent',
            quality_score=0.7,
            diversity_score=0.5,
            completeness_score=0.6,
            cluster_summary=f"Cluster containing {len(news_items)} news items about {topics[0].main_topic if topics else 'various topics'}",
            key_insights=[],
            trend_indicators=[]
        )
    
    async def _optimize_cluster_quality(self, clusters: Dict[str, TopicClusterAdvanced]) -> Dict[str, TopicClusterAdvanced]:
        """优化集群质量"""
        logger.info("Optimizing cluster quality")
        
        # 这里可以实现集群合并、分裂等优化策略
        # 暂时返回原始集群
        optimized_clusters = clusters.copy()
        
        # 移除质量过低的集群
        quality_threshold = 0.3
        clusters_to_remove = []
        
        for cluster_id, cluster in optimized_clusters.items():
            if cluster.quality_score < quality_threshold:
                logger.warning(f"Removing low quality cluster: {cluster_id}")
                clusters_to_remove.append(cluster_id)
        
        for cluster_id in clusters_to_remove:
            del optimized_clusters[cluster_id]
        
        logger.info(f"Cluster optimization completed - {len(optimized_clusters)} clusters retained")
        return optimized_clusters
    
    def _generate_clustering_metadata(self, news_items: List[NewsItem], 
                                    clusters: Dict[str, TopicClusterAdvanced], 
                                    start_time: float) -> Dict:
        """生成聚类元数据"""
        total_time = time.time() - start_time
        
        cluster_sizes = [cluster.news_count for cluster in clusters.values()]
        avg_quality = sum(cluster.quality_score for cluster in clusters.values()) / len(clusters) if clusters else 0
        
        return {
            "execution_id": self.execution_id,
            "total_news_items": len(news_items),
            "total_clusters": len(clusters),
            "processing_time": total_time,
            "average_cluster_size": sum(cluster_sizes) / len(cluster_sizes) if cluster_sizes else 0,
            "largest_cluster_size": max(cluster_sizes) if cluster_sizes else 0,
            "smallest_cluster_size": min(cluster_sizes) if cluster_sizes else 0,
            "average_quality_score": avg_quality,
            "clustering_efficiency": len(news_items) / total_time if total_time > 0 else 0,
            "config_used": {
                "min_cluster_size": self.config.min_cluster_size,
                "max_cluster_size": self.config.max_cluster_size,
                "target_cluster_count": self.config.target_cluster_count,
                "similarity_threshold": self.config.similarity_threshold
            },
            "cluster_distribution": {
                str(size): cluster_sizes.count(size) for size in set(cluster_sizes)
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