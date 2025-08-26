#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Smart News Workflow State Model
智能新闻工作流状态模型 - 基于LangGraph的状态管理
"""
from typing import Dict, List, Optional, Any
from pydantic import BaseModel, Field
from datetime import datetime


class NewsItem(BaseModel):
    """新闻条目数据模型"""
    title: str = Field(description="新闻标题")
    summary: str = Field(description="新闻摘要")
    content: str = Field(description="新闻内容")
    link: str = Field(description="新闻链接")
    published: str = Field(description="发布时间")
    source_name: str = Field(description="新闻源名称")
    source_category: str = Field(description="新闻源分类")
    source_link: str = Field(description="新闻源链接")
    full_text: str = Field(description="用于分析的完整文本")
    # 新增字段用于话题聚类
    extracted_topic: Optional[Dict] = Field(default=None, description="LLM提取的话题信息")
    cluster_id: Optional[str] = Field(default=None, description="所属话题集群ID")
    relevance_score: Optional[float] = Field(default=None, description="与参考文案的相关度")
    selection_reason: Optional[str] = Field(default=None, description="选择理由")


class ReferenceAnalysis(BaseModel):
    """参考文案分析结果"""
    core_topics: List[str] = Field(description="核心话题列表")
    key_entities: List[str] = Field(description="关键实体")
    event_types: List[str] = Field(description="事件类型")
    geographic_focus: List[str] = Field(description="地理焦点")
    time_frame: str = Field(description="时间框架")
    content_depth: str = Field(description="内容深度")
    writing_style: str = Field(description="写作风格")
    target_audience: str = Field(description="目标受众")
    key_keywords: List[str] = Field(description="关键词列表")
    narrative_angle: str = Field(description="叙述角度")
    information_density: str = Field(description="信息密度")
    content_structure: Dict = Field(description="内容结构分析")


class TopicCluster(BaseModel):
    """话题集群数据模型"""
    cluster_id: str = Field(description="集群唯一标识")
    cluster_name: str = Field(description="集群名称")
    core_topic: str = Field(description="核心话题")
    keywords: List[str] = Field(description="关键词列表")
    news_count: int = Field(description="包含的新闻数量")
    geographic_scope: List[str] = Field(description="地理范围")
    time_span: str = Field(description="时间跨度")
    cluster_summary: str = Field(description="集群摘要")
    relevance_indicators: List[str] = Field(description="相关性指标")


class ClusterEvaluation(BaseModel):
    """集群评估结果"""
    cluster_id: str = Field(description="集群ID")
    cluster_name: str = Field(description="集群名称")
    relevance_score: float = Field(description="总体相关度 0-1")
    topic_similarity: float = Field(description="话题相似度")
    entity_overlap: float = Field(description="实体重叠度")
    geographic_match: float = Field(description="地理匹配度")
    content_style_match: float = Field(description="内容风格匹配度")
    temporal_relevance: float = Field(description="时效性相关度")
    matching_reasons: List[str] = Field(description="匹配原因")
    potential_value: float = Field(description="内容价值潜力")
    recommendation: str = Field(description="推荐等级")
    news_samples: List[NewsItem] = Field(description="代表性新闻样本")


class ContentCreationPlan(BaseModel):
    """内容创作计划"""
    selected_clusters: List[str] = Field(description="选中的集群ID列表")
    content_strategy: str = Field(description="内容创作策略")
    style_guidance: Dict = Field(description="风格指导")
    structure_template: Dict = Field(description="结构模板")
    key_points: List[str] = Field(description="关键要点")
    creative_angles: List[str] = Field(description="创作角度")
    expected_length: int = Field(description="预期长度")
    quality_requirements: List[str] = Field(description="质量要求")


class CreatedContent(BaseModel):
    """创作的内容"""
    broadcast_title: str = Field(description="播报标题")
    full_broadcast_text: str = Field(description="完整播报文本")
    broadcast_duration: str = Field(description="播报时长")
    tone_style: str = Field(description="语调风格")
    target_audience: str = Field(description="目标受众")
    generated_at: str = Field(description="生成时间")
    content_metadata: Dict = Field(description="内容元数据")
    quality_score: float = Field(description="内容质量评分")
    innovation_points: List[str] = Field(description="内容创新点")
    source_attribution: List[str] = Field(description="来源归属")


class SmartWorkflowState(BaseModel):
    """智能新闻工作流状态模型"""
    
    # 输入参数
    reference_text: str = Field(description="参考文案原文")
    target_language: str = Field(default="English", description="目标语言")
    max_news_per_source: int = Field(default=10, description="每个RSS源最大新闻数")
    similarity_threshold: float = Field(default=0.7, description="相似度阈值")
    content_count: int = Field(default=3, description="生成内容数量")
    
    # Phase 1: 参考文案分析
    reference_analysis: Optional[ReferenceAnalysis] = Field(default=None, description="参考文案分析结果")
    analysis_confidence: Optional[float] = Field(default=None, description="分析置信度")
    
    # Phase 2: RSS解析和预处理
    all_news_raw: Optional[List[NewsItem]] = Field(default=None, description="全量原始新闻数据")
    processed_news: Optional[List[NewsItem]] = Field(default=None, description="预处理后的新闻数据")
    parsing_statistics: Optional[Dict] = Field(default=None, description="解析统计信息")
    
    # Phase 3: 话题聚类
    extracted_topics: Optional[List[Dict]] = Field(default=None, description="提取的话题信息")
    topic_clusters: Optional[Dict[str, TopicCluster]] = Field(default=None, description="话题集群字典")
    clustering_metadata: Optional[Dict] = Field(default=None, description="聚类元数据")
    
    # Phase 4: 集群评估和匹配
    cluster_evaluations: Optional[List[ClusterEvaluation]] = Field(default=None, description="集群评估结果")
    matching_scores: Optional[Dict[str, float]] = Field(default=None, description="匹配分数字典")
    
    # Phase 5: 智能选题
    selected_topics: Optional[List[str]] = Field(default=None, description="选中的话题集群")
    selected_news: Optional[List[NewsItem]] = Field(default=None, description="选中的新闻条目")
    selection_strategy: Optional[str] = Field(default=None, description="选题策略说明")
    
    # Phase 6: 内容创作
    creation_plan: Optional[ContentCreationPlan] = Field(default=None, description="内容创作计划")
    created_content: Optional[CreatedContent] = Field(default=None, description="创作的内容")
    
    # Phase 7: 后续处理（复用现有流程）
    translated_content: Optional[Dict] = Field(default=None, description="翻译后的内容")
    polished_content: Optional[Dict] = Field(default=None, description="润色后的内容")
    
    # 最终输出
    final_output: Optional[Dict[str, Any]] = Field(default=None, description="最终输出结果")
    
    # 错误和状态管理
    error: Optional[str] = Field(default=None, description="错误信息")
    current_phase: str = Field(default="init", description="当前处理阶段")
    phase_progress: Dict[str, str] = Field(default_factory=dict, description="各阶段进度状态")
    
    # 重试和恢复机制
    retry_counts: Dict[str, int] = Field(default_factory=dict, description="各节点重试次数")
    recovery_data: Optional[Dict] = Field(default=None, description="恢复用数据")
    
    # 性能和统计
    processing_time: Dict[str, float] = Field(default_factory=dict, description="各阶段处理时间")
    llm_call_counts: Dict[str, int] = Field(default_factory=dict, description="LLM调用统计")
    quality_metrics: Dict[str, float] = Field(default_factory=dict, description="质量指标")
    
    class Config:
        """Pydantic配置"""
        arbitrary_types_allowed = True
        json_encoders = {
            datetime: lambda dt: dt.isoformat()
        }

    def update_phase(self, phase: str, status: str = "completed"):
        """更新处理阶段状态"""
        self.current_phase = phase
        self.phase_progress[phase] = status
    
    def add_error(self, error_msg: str, phase: str = None):
        """添加错误信息"""
        if phase:
            self.error = f"[{phase}] {error_msg}"
        else:
            self.error = error_msg
        
        if phase:
            self.phase_progress[phase] = "failed"
    
    def increment_retry(self, node_name: str) -> int:
        """增加重试计数"""
        if node_name not in self.retry_counts:
            self.retry_counts[node_name] = 0
        self.retry_counts[node_name] += 1
        return self.retry_counts[node_name]
    
    def record_processing_time(self, phase: str, duration: float):
        """记录处理时间"""
        self.processing_time[phase] = duration
    
    def increment_llm_calls(self, operation: str):
        """增加LLM调用计数"""
        if operation not in self.llm_call_counts:
            self.llm_call_counts[operation] = 0
        self.llm_call_counts[operation] += 1
    
    def get_statistics(self) -> Dict:
        """获取统计信息"""
        return {
            "total_news_processed": len(self.processed_news) if self.processed_news else 0,
            "topic_clusters_found": len(self.topic_clusters) if self.topic_clusters else 0,
            "selected_news_count": len(self.selected_news) if self.selected_news else 0,
            "processing_time": self.processing_time,
            "llm_call_counts": self.llm_call_counts,
            "retry_counts": self.retry_counts,
            "quality_metrics": self.quality_metrics,
            "phase_progress": self.phase_progress
        }