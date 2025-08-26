#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Content Data Models
内容数据模型 - 定义所有内容相关的数据结构
"""
from typing import Dict, List, Optional, Any, Union
from pydantic import BaseModel, Field, validator
from datetime import datetime
from enum import Enum


class ContentType(str, Enum):
    """内容类型枚举"""
    BREAKING = "breaking"
    ANALYSIS = "analysis"
    FEATURE = "feature"
    INVESTIGATION = "investigation"
    OPINION = "opinion"
    SUMMARY = "summary"


class GeographicScope(str, Enum):
    """地理范围枚举"""
    GLOBAL = "global"
    REGIONAL = "regional"
    NATIONAL = "national"
    LOCAL = "local"
    CROSS_BORDER = "cross_border"


class TopicCategory(str, Enum):
    """话题类别枚举"""
    POLITICS = "politics"
    ECONOMY = "economy"
    TECHNOLOGY = "technology"
    SCIENCE = "science"
    HEALTH = "health"
    ENVIRONMENT = "environment"
    SOCIETY = "society"
    CULTURE = "culture"
    SPORTS = "sports"
    ENTERTAINMENT = "entertainment"
    MILITARY = "military"
    EDUCATION = "education"
    INTERNATIONAL = "international"
    DOMESTIC = "domestic"


class ProcessingPhase(str, Enum):
    """处理阶段枚举"""
    INIT = "init"
    REFERENCE_ANALYSIS = "reference_analysis"
    RSS_PARSING = "rss_parsing"
    CONTENT_PREPROCESSING = "content_preprocessing"
    TOPIC_CLUSTERING = "topic_clustering"
    CLUSTER_EVALUATION = "cluster_evaluation"
    TOPIC_SELECTION = "topic_selection"
    CONTENT_CREATION = "content_creation"
    POST_PROCESSING = "post_processing"
    TRANSLATION = "translation"
    POLISHING = "polishing"
    VALIDATION = "validation"
    FORMATTING = "formatting"
    COMPLETED = "completed"
    ERROR = "error"


class QualityLevel(str, Enum):
    """质量等级枚举"""
    EXCELLENT = "excellent"
    GOOD = "good"
    ACCEPTABLE = "acceptable"
    POOR = "poor"
    UNACCEPTABLE = "unacceptable"


class ExtractedTopic(BaseModel):
    """LLM提取的话题信息"""
    main_topic: str = Field(description="主要话题")
    keywords: List[str] = Field(description="关键词列表")
    sub_topics: List[str] = Field(default_factory=list, description="子话题")
    geographic_scope: GeographicScope = Field(default=GeographicScope.REGIONAL, description="地理范围")
    topic_category: TopicCategory = Field(description="话题类别")
    entities: List[str] = Field(default_factory=list, description="相关实体")
    temporal_context: str = Field(default="current", description="时间背景")
    urgency_level: str = Field(default="medium", description="紧急程度")
    complexity_score: float = Field(default=0.5, description="复杂度评分 0-1")
    
    @validator('complexity_score')
    def validate_complexity_score(cls, v):
        if not 0 <= v <= 1:
            raise ValueError('complexity_score must be between 0 and 1')
        return v


class TopicClusterAdvanced(BaseModel):
    """高级话题集群模型"""
    cluster_id: str = Field(description="集群唯一标识")
    cluster_name: str = Field(description="集群名称")
    core_topic: str = Field(description="核心话题")
    
    # 内容特征
    keywords: List[str] = Field(description="关键词列表")
    entities: List[str] = Field(description="相关实体列表")
    geographic_scope: List[GeographicScope] = Field(description="地理范围")
    topic_categories: List[TopicCategory] = Field(description="话题类别")
    
    # 集群统计
    news_count: int = Field(description="包含的新闻数量")
    avg_content_length: float = Field(description="平均内容长度")
    time_span: str = Field(description="时间跨度")
    
    # 内容质量
    quality_score: float = Field(description="集群质量评分 0-1")
    diversity_score: float = Field(description="多样性评分 0-1")
    completeness_score: float = Field(description="完整性评分 0-1")
    
    # 描述信息
    cluster_summary: str = Field(description="集群摘要")
    key_insights: List[str] = Field(default_factory=list, description="关键洞察")
    trend_indicators: List[str] = Field(default_factory=list, description="趋势指标")
    
    # 关联性分析
    related_clusters: List[str] = Field(default_factory=list, description="相关集群ID")
    cross_references: List[str] = Field(default_factory=list, description="交叉引用")
    
    @validator('quality_score', 'diversity_score', 'completeness_score')
    def validate_scores(cls, v):
        if not 0 <= v <= 1:
            raise ValueError('Score must be between 0 and 1')
        return v


class RelevanceAnalysis(BaseModel):
    """相关性分析结果"""
    overall_score: float = Field(description="总体相关度 0-1")
    
    # 分维度评分
    semantic_similarity: float = Field(description="语义相似度")
    topic_alignment: float = Field(description="话题对齐度")
    entity_overlap: float = Field(description="实体重叠度")
    temporal_relevance: float = Field(description="时间相关性")
    geographic_match: float = Field(description="地理匹配度")
    style_consistency: float = Field(description="风格一致性")
    content_depth_match: float = Field(description="内容深度匹配")
    
    # 分析细节
    matching_keywords: List[str] = Field(default_factory=list, description="匹配的关键词")
    matching_entities: List[str] = Field(default_factory=list, description="匹配的实体")
    matching_topics: List[str] = Field(default_factory=list, description="匹配的话题")
    
    # 推理过程
    reasoning_chain: List[str] = Field(default_factory=list, description="推理链条")
    confidence_factors: List[str] = Field(default_factory=list, description="置信度因子")
    uncertainty_factors: List[str] = Field(default_factory=list, description="不确定性因子")
    
    # 推荐信息
    recommendation_level: str = Field(description="推荐等级")
    recommendation_reasons: List[str] = Field(default_factory=list, description="推荐理由")
    potential_issues: List[str] = Field(default_factory=list, description="潜在问题")
    
    @validator('overall_score', 'semantic_similarity', 'topic_alignment', 'entity_overlap',
              'temporal_relevance', 'geographic_match', 'style_consistency', 'content_depth_match')
    def validate_scores(cls, v):
        if not 0 <= v <= 1:
            raise ValueError('All scores must be between 0 and 1')
        return v


class ContentCreationStrategy(BaseModel):
    """内容创作策略"""
    strategy_name: str = Field(description="策略名称")
    approach: str = Field(description="创作方法")
    
    # 结构规划
    content_structure: Dict[str, Any] = Field(description="内容结构")
    section_allocation: Dict[str, float] = Field(description="章节分配比例")
    narrative_flow: List[str] = Field(description="叙述流程")
    
    # 风格指导
    tone_guidance: Dict[str, str] = Field(description="语调指导")
    style_requirements: List[str] = Field(description="风格要求")
    language_level: str = Field(description="语言水平要求")
    
    # 内容要求
    key_points: List[str] = Field(description="关键要点")
    must_include: List[str] = Field(description="必须包含的内容")
    should_avoid: List[str] = Field(description="应该避免的内容")
    
    # 质量标准
    quality_criteria: Dict[str, str] = Field(description="质量标准")
    success_metrics: Dict[str, float] = Field(description="成功指标")
    
    # 创新要求
    innovation_targets: List[str] = Field(description="创新目标")
    creative_constraints: List[str] = Field(description="创意约束")


class ContentQualityAssessment(BaseModel):
    """内容质量评估"""
    overall_quality: QualityLevel = Field(description="总体质量等级")
    quality_score: float = Field(description="质量评分 0-1")
    
    # 分维度评估
    accuracy_score: float = Field(description="准确性评分")
    completeness_score: float = Field(description="完整性评分")
    clarity_score: float = Field(description="清晰度评分")
    engagement_score: float = Field(description="吸引力评分")
    originality_score: float = Field(description="原创性评分")
    style_consistency: float = Field(description="风格一致性")
    
    # 详细反馈
    strengths: List[str] = Field(default_factory=list, description="优点")
    weaknesses: List[str] = Field(default_factory=list, description="缺点")
    improvement_suggestions: List[str] = Field(default_factory=list, description="改进建议")
    
    # 具体问题
    factual_issues: List[str] = Field(default_factory=list, description="事实性问题")
    structural_issues: List[str] = Field(default_factory=list, description="结构性问题")
    language_issues: List[str] = Field(default_factory=list, description="语言问题")
    
    @validator('quality_score', 'accuracy_score', 'completeness_score', 'clarity_score',
              'engagement_score', 'originality_score', 'style_consistency')
    def validate_scores(cls, v):
        if not 0 <= v <= 1:
            raise ValueError('All scores must be between 0 and 1')
        return v


class ProcessingMetrics(BaseModel):
    """处理性能指标"""
    total_processing_time: float = Field(description="总处理时间(秒)")
    phase_timings: Dict[str, float] = Field(default_factory=dict, description="各阶段耗时")
    
    # LLM调用统计
    llm_calls_total: int = Field(default=0, description="LLM总调用次数")
    llm_calls_by_operation: Dict[str, int] = Field(default_factory=dict, description="按操作的LLM调用")
    llm_response_times: Dict[str, float] = Field(default_factory=dict, description="LLM响应时间")
    
    # 数据量统计
    total_news_processed: int = Field(default=0, description="处理的新闻总数")
    clusters_generated: int = Field(default=0, description="生成的集群数")
    news_selected: int = Field(default=0, description="最终选择的新闻数")
    
    # 错误统计
    error_count: int = Field(default=0, description="错误总数")
    retry_count: int = Field(default=0, description="重试总数")
    recovery_count: int = Field(default=0, description="恢复次数")
    
    # 效率指标
    news_per_second: float = Field(default=0.0, description="每秒处理新闻数")
    clustering_efficiency: float = Field(default=0.0, description="聚类效率")
    selection_precision: float = Field(default=0.0, description="选择精度")


class WorkflowResult(BaseModel):
    """工作流执行结果"""
    success: bool = Field(description="是否成功")
    final_content: Optional[Dict[str, Any]] = Field(default=None, description="最终内容")
    
    # 执行信息
    execution_id: str = Field(description="执行ID")
    start_time: datetime = Field(description="开始时间")
    end_time: Optional[datetime] = Field(default=None, description="结束时间")
    duration: Optional[float] = Field(default=None, description="执行时长")
    
    # 结果统计
    processing_metrics: ProcessingMetrics = Field(description="处理指标")
    quality_assessment: Optional[ContentQualityAssessment] = Field(default=None, description="质量评估")
    
    # 错误和警告
    errors: List[str] = Field(default_factory=list, description="错误列表")
    warnings: List[str] = Field(default_factory=list, description="警告列表")
    
    # 调试信息
    debug_info: Dict[str, Any] = Field(default_factory=dict, description="调试信息")
    intermediate_results: Dict[str, Any] = Field(default_factory=dict, description="中间结果")
    
    class Config:
        json_encoders = {
            datetime: lambda dt: dt.isoformat()
        }