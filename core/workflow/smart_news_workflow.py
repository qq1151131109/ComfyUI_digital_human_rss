#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Smart News Workflow
智能新闻工作流 - 基于LangGraph的完整实现
"""
import json
import time
import uuid
from datetime import datetime
from typing import Dict, List, Optional, Any

from langchain_core.messages import HumanMessage
from langgraph.graph import StateGraph, END
from pydantic import BaseModel

from core.logger.logger_config import get_logger
from core.models.smart_workflow_state import SmartWorkflowState, NewsItem
from core.models.content_models import ProcessingPhase, WorkflowResult, ProcessingMetrics
from core.workflow.quota_retry_manager import QuotaAwareWorkflow
from core.optimization.performance_optimizer import global_optimizer
from core.utils.utils import safe_json_parse, clean_text_content

# 导入各个功能模块
from core.workflow.reference_analyzer import ReferenceContentAnalyzer
from core.workflow.rss_parser import ComprehensiveRSSParser
from core.workflow.topic_clustering import TopicClusteringEngine
from core.workflow.content_selector import ContentSelector
from core.workflow.content_creator import ContentCreator
from core.workflow.smart_workflow_integrator import SmartWorkflowIntegrator

logger = get_logger("smart_news_workflow")


class SmartNewsWorkflow(QuotaAwareWorkflow):
    """智能新闻工作流主类"""
    
    def __init__(self, language: str = "English", retry_config: str = "default"):
        """
        初始化智能新闻工作流
        
        Args:
            language: 目标语言
            retry_config: 重试配置
        """
        super().__init__(language, retry_config)
        self.execution_id = str(uuid.uuid4())
        self.start_time = datetime.now()
        
        # 初始化各功能模块
        self.reference_analyzer = ReferenceContentAnalyzer(self.llm)
        self.rss_parser = ComprehensiveRSSParser()
        self.clustering_engine = TopicClusteringEngine(self.llm)
        self.content_selector = ContentSelector(self.llm)
        self.content_creator = ContentCreator(self.llm)
        self.workflow_integrator = SmartWorkflowIntegrator(language, retry_config)
        
        logger.info(f"SmartNewsWorkflow initialized - ID: {self.execution_id}, Language: {language}")
    
    def create_smart_workflow(self) -> StateGraph:
        """
        创建智能新闻工作流图
        
        Returns:
            StateGraph: LangGraph工作流图
        """
        logger.info("Creating smart news workflow graph")
        
        # 创建状态图
        workflow = StateGraph(SmartWorkflowState)
        
        # 添加所有节点
        workflow.add_node("analyze_reference", self.analyze_reference_content)
        workflow.add_node("parse_all_rss", self.parse_all_rss_sources)
        workflow.add_node("preprocess_content", self.preprocess_news_content)
        workflow.add_node("cluster_topics", self.cluster_news_topics)
        workflow.add_node("evaluate_clusters", self.evaluate_topic_clusters)
        workflow.add_node("select_topics", self.select_relevant_topics)
        workflow.add_node("create_content", self.create_news_content)
        workflow.add_node("integrate_post_processing", self.integrate_post_processing)
        workflow.add_node("format_output", self.format_final_output)
        
        # 设置入口点
        workflow.set_entry_point("analyze_reference")
        
        # 定义工作流连接
        workflow.add_edge("analyze_reference", "parse_all_rss")
        workflow.add_edge("parse_all_rss", "preprocess_content")
        workflow.add_edge("preprocess_content", "cluster_topics")
        workflow.add_edge("cluster_topics", "evaluate_clusters")
        workflow.add_edge("evaluate_clusters", "select_topics")
        workflow.add_edge("select_topics", "create_content")
        workflow.add_edge("create_content", "integrate_post_processing")
        
        # 添加条件边 - 后处理完成后的路由
        def post_processing_condition(state: SmartWorkflowState):
            """后处理完成后的条件判断"""
            if state.error:
                # 有错误，直接进入格式化输出
                return "format_with_error"
            else:
                # 无错误，正常完成
                return "success"
        
        # 添加条件边：后处理完成后的路由
        workflow.add_conditional_edges(
            "integrate_post_processing",
            post_processing_condition,
            {
                "success": "format_output",
                "format_with_error": "format_output"
            }
        )
        
        
        workflow.add_edge("format_output", END)
        
        logger.info("Smart workflow graph created successfully")
        return workflow
    
    # ========== 工作流节点实现 ==========
    
    def analyze_reference_content(self, state: SmartWorkflowState) -> SmartWorkflowState:
        """
        分析参考文案内容
        
        Args:
            state: 工作流状态
            
        Returns:
            SmartWorkflowState: 更新后的状态
        """
        start_time = time.time()
        state.update_phase(ProcessingPhase.REFERENCE_ANALYSIS, "processing")
        
        # 开始性能监控
        phase_id = global_optimizer.start_workflow_phase("reference_analysis")
        
        try:
            logger.info("Starting reference content analysis")
            
            if not state.reference_text or not state.reference_text.strip():
                state.add_error("参考文案不能为空", ProcessingPhase.REFERENCE_ANALYSIS)
                return state
            
            # 临时实现 - 后续将使用专门的ReferenceAnalyzer
            analysis_prompt = self._build_reference_analysis_prompt(state.reference_text)
            
            state.increment_llm_calls("reference_analysis")
            response = self.safe_llm_call(
                [HumanMessage(content=analysis_prompt)],
                "Reference content analysis"
            )
            
            if response is None:
                state.add_error("参考文案分析失败：LLM调用失败", ProcessingPhase.REFERENCE_ANALYSIS)
                return state
            
            try:
                analysis_result = safe_json_parse(str(response.content))
                if not analysis_result:
                    state.add_error("参考文案分析失败：解析结果为空", ProcessingPhase.REFERENCE_ANALYSIS)
                    return state
                
                # 将分析结果存储到状态中
                from core.models.smart_workflow_state import ReferenceAnalysis
                state.reference_analysis = ReferenceAnalysis(**analysis_result)
                state.analysis_confidence = analysis_result.get("confidence_score", 0.8)
                
                state.update_phase(ProcessingPhase.REFERENCE_ANALYSIS, "completed")
                logger.info("Reference content analysis completed successfully")
                
            except Exception as e:
                state.add_error(f"参考文案分析失败：结果解析错误 - {e}", ProcessingPhase.REFERENCE_ANALYSIS)
                return state
                
        except Exception as e:
            logger.error(f"Reference analysis error: {e}")
            state.add_error(f"参考文案分析异常：{e}", ProcessingPhase.REFERENCE_ANALYSIS)
        
        finally:
            duration = time.time() - start_time
            state.record_processing_time(ProcessingPhase.REFERENCE_ANALYSIS, duration)
            
            # 结束性能监控
            llm_calls = 1 if not state.error else 0
            errors = [state.error] if state.error else []
            global_optimizer.end_workflow_phase("reference_analysis", llm_calls=llm_calls, errors=errors)
        
        return state
    
    def parse_all_rss_sources(self, state: SmartWorkflowState) -> SmartWorkflowState:
        """
        解析所有RSS源
        
        Args:
            state: 工作流状态
            
        Returns:
            SmartWorkflowState: 更新后的状态
        """
        start_time = time.time()
        state.update_phase(ProcessingPhase.RSS_PARSING, "processing")
        
        try:
            logger.info("Starting RSS sources parsing")
            
            # 临时实现 - 后续将使用专门的ComprehensiveRSSParser
            # 这里先使用基础实现，确保工作流能够运行
            
            # 加载RSS配置
            import os
            rss_config_path = "config/rss.json"
            if not os.path.exists(rss_config_path):
                state.add_error("RSS配置文件不存在", ProcessingPhase.RSS_PARSING)
                return state
            
            with open(rss_config_path, 'r', encoding='utf-8') as f:
                rss_config = json.load(f)
            
            # 临时实现：只解析前几个源作为演示
            all_news = []
            source_count = 0
            max_sources = 5  # 限制源数量以加快演示
            
            for category, sources in rss_config.items():
                if source_count >= max_sources:
                    break
                    
                for source in sources[:2]:  # 每个类别最多2个源
                    if source_count >= max_sources:
                        break
                    
                    try:
                        # 这里应该调用RSS解析逻辑
                        # 临时创建一些模拟数据
                        mock_news = [
                            NewsItem(
                                title=f"Sample news from {source['name']} - {i}",
                                summary=f"This is a sample summary for news {i}",
                                content=f"Sample content for news {i} from {source['name']}",
                                link=f"{source['link']}/news-{i}",
                                published=datetime.now().isoformat(),
                                source_name=source['name'],
                                source_category=category,
                                source_link=source['link'],
                                full_text=f"Sample news from {source['name']} - {i}. This is a sample summary for news {i}. Sample content for news {i} from {source['name']}"
                            ) for i in range(3)
                        ]
                        all_news.extend(mock_news)
                        source_count += 1
                        
                    except Exception as e:
                        logger.warning(f"Failed to parse source {source['name']}: {e}")
                        continue
            
            state.all_news_raw = all_news
            state.parsing_statistics = {
                "total_sources_attempted": source_count,
                "total_news_found": len(all_news),
                "sources_succeeded": source_count,
                "sources_failed": 0
            }
            
            state.update_phase(ProcessingPhase.RSS_PARSING, "completed")
            logger.info(f"RSS parsing completed - {len(all_news)} news items found")
            
        except Exception as e:
            logger.error(f"RSS parsing error: {e}")
            state.add_error(f"RSS解析异常：{e}", ProcessingPhase.RSS_PARSING)
        
        finally:
            duration = time.time() - start_time
            state.record_processing_time(ProcessingPhase.RSS_PARSING, duration)
        
        return state
    
    def preprocess_news_content(self, state: SmartWorkflowState) -> SmartWorkflowState:
        """
        预处理新闻内容
        
        Args:
            state: 工作流状态
            
        Returns:
            SmartWorkflowState: 更新后的状态
        """
        start_time = time.time()
        state.update_phase(ProcessingPhase.CONTENT_PREPROCESSING, "processing")
        
        try:
            logger.info("Starting content preprocessing")
            
            if not state.all_news_raw:
                state.add_error("没有原始新闻数据可供处理", ProcessingPhase.CONTENT_PREPROCESSING)
                return state
            
            processed_news = []
            for news in state.all_news_raw:
                # 内容清理和处理
                processed_news_item = NewsItem(
                    title=clean_text_content(news.title),
                    summary=clean_text_content(news.summary),
                    content=clean_text_content(news.content),
                    link=news.link,
                    published=news.published,
                    source_name=news.source_name,
                    source_category=news.source_category,
                    source_link=news.source_link,
                    full_text=clean_text_content(news.full_text)
                )
                
                # 过滤掉内容太少的新闻
                if len(processed_news_item.full_text.strip()) > 50:
                    processed_news.append(processed_news_item)
            
            state.processed_news = processed_news
            state.update_phase(ProcessingPhase.CONTENT_PREPROCESSING, "completed")
            logger.info(f"Content preprocessing completed - {len(processed_news)} items processed")
            
        except Exception as e:
            logger.error(f"Content preprocessing error: {e}")
            state.add_error(f"内容预处理异常：{e}", ProcessingPhase.CONTENT_PREPROCESSING)
        
        finally:
            duration = time.time() - start_time
            state.record_processing_time(ProcessingPhase.CONTENT_PREPROCESSING, duration)
        
        return state
    
    def cluster_news_topics(self, state: SmartWorkflowState) -> SmartWorkflowState:
        """
        聚类新闻话题
        
        Args:
            state: 工作流状态
            
        Returns:
            SmartWorkflowState: 更新后的状态
        """
        start_time = time.time()
        state.update_phase(ProcessingPhase.TOPIC_CLUSTERING, "processing")
        
        try:
            logger.info("Starting topic clustering")
            
            if not state.processed_news:
                state.add_error("没有预处理的新闻数据", ProcessingPhase.TOPIC_CLUSTERING)
                return state
            
            # 临时实现 - 后续使用专门的TopicClusteringEngine
            # 这里先创建一个简单的聚类演示
            
            # 提取话题
            topics_extraction_prompt = self._build_topics_extraction_prompt(state.processed_news[:10])
            
            state.increment_llm_calls("topic_extraction")
            response = self.safe_llm_call(
                [HumanMessage(content=topics_extraction_prompt)],
                "Topic extraction"
            )
            
            if response is None:
                state.add_error("话题提取失败：LLM调用失败", ProcessingPhase.TOPIC_CLUSTERING)
                return state
            
            try:
                topics_result = safe_json_parse(str(response.content))
                state.extracted_topics = topics_result.get("topics", [])
                
                # 简单聚类实现
                clusters = self._perform_simple_clustering(state.processed_news, state.extracted_topics)
                state.topic_clusters = clusters
                
                state.clustering_metadata = {
                    "total_news": len(state.processed_news),
                    "clusters_found": len(clusters),
                    "clustering_method": "llm_guided_simple"
                }
                
                state.update_phase(ProcessingPhase.TOPIC_CLUSTERING, "completed")
                logger.info(f"Topic clustering completed - {len(clusters)} clusters found")
                
            except Exception as e:
                state.add_error(f"话题聚类失败：结果处理错误 - {e}", ProcessingPhase.TOPIC_CLUSTERING)
                return state
                
        except Exception as e:
            logger.error(f"Topic clustering error: {e}")
            state.add_error(f"话题聚类异常：{e}", ProcessingPhase.TOPIC_CLUSTERING)
        
        finally:
            duration = time.time() - start_time
            state.record_processing_time(ProcessingPhase.TOPIC_CLUSTERING, duration)
        
        return state
    
    def evaluate_topic_clusters(self, state: SmartWorkflowState) -> SmartWorkflowState:
        """
        评估话题集群与参考内容的匹配度
        
        Args:
            state: 工作流状态
            
        Returns:
            SmartWorkflowState: 更新后的状态
        """
        start_time = time.time()
        state.update_phase(ProcessingPhase.CLUSTER_EVALUATION, "processing")
        
        try:
            logger.info("Starting cluster evaluation")
            
            if not state.topic_clusters or not state.reference_analysis:
                state.add_error("缺少话题集群或参考分析数据", ProcessingPhase.CLUSTER_EVALUATION)
                return state
            
            # 临时实现
            cluster_evaluations = []
            matching_scores = {}
            
            for cluster_name, cluster_data in state.topic_clusters.items():
                # 创建评估prompt
                evaluation_prompt = self._build_cluster_evaluation_prompt(
                    state.reference_analysis, cluster_name, cluster_data
                )
                
                state.increment_llm_calls("cluster_evaluation")
                response = self.safe_llm_call(
                    [HumanMessage(content=evaluation_prompt)],
                    "Cluster evaluation"
                )
                
                if response:
                    try:
                        eval_result = safe_json_parse(str(response.content))
                        matching_scores[cluster_name] = eval_result.get("relevance_score", 0.5)
                        # 这里应该创建ClusterEvaluation对象，暂时简化
                        cluster_evaluations.append({
                            "cluster_name": cluster_name,
                            "evaluation": eval_result
                        })
                    except:
                        matching_scores[cluster_name] = 0.5
            
            state.cluster_evaluations = cluster_evaluations
            state.matching_scores = matching_scores
            
            state.update_phase(ProcessingPhase.CLUSTER_EVALUATION, "completed")
            logger.info("Cluster evaluation completed")
            
        except Exception as e:
            logger.error(f"Cluster evaluation error: {e}")
            state.add_error(f"集群评估异常：{e}", ProcessingPhase.CLUSTER_EVALUATION)
        
        finally:
            duration = time.time() - start_time
            state.record_processing_time(ProcessingPhase.CLUSTER_EVALUATION, duration)
        
        return state
    
    def select_relevant_topics(self, state: SmartWorkflowState) -> SmartWorkflowState:
        """
        选择相关的话题
        
        Args:
            state: 工作流状态
            
        Returns:
            SmartWorkflowState: 更新后的状态
        """
        start_time = time.time()
        state.update_phase(ProcessingPhase.TOPIC_SELECTION, "processing")
        
        try:
            logger.info("Starting topic selection")
            
            if not state.matching_scores:
                state.add_error("没有匹配分数数据", ProcessingPhase.TOPIC_SELECTION)
                return state
            
            # 选择评分最高的话题
            sorted_topics = sorted(
                state.matching_scores.items(), 
                key=lambda x: x[1], 
                reverse=True
            )
            
            # 选择前几个最相关的话题
            max_topics = min(state.content_count, len(sorted_topics))
            selected_topics = [topic[0] for topic in sorted_topics[:max_topics] if topic[1] >= state.similarity_threshold]
            
            if not selected_topics:
                # 如果没有超过阈值的，至少选择一个最高分的
                selected_topics = [sorted_topics[0][0]] if sorted_topics else []
            
            state.selected_topics = selected_topics
            
            # 收集选中的新闻
            selected_news = []
            for topic in selected_topics:
                if topic in state.topic_clusters:
                    cluster = state.topic_clusters[topic]
                    if hasattr(cluster, 'news_items'):
                        selected_news.extend(cluster.news_items)
                    # 临时实现：假设cluster是简单字典
                    elif isinstance(cluster, dict) and 'news_items' in cluster:
                        selected_news.extend(cluster['news_items'])
            
            state.selected_news = selected_news[:10]  # 限制数量
            state.selection_strategy = f"基于相似度阈值{state.similarity_threshold}选择了{len(selected_topics)}个最相关的话题"
            
            state.update_phase(ProcessingPhase.TOPIC_SELECTION, "completed")
            logger.info(f"Topic selection completed - {len(selected_topics)} topics selected")
            
        except Exception as e:
            logger.error(f"Topic selection error: {e}")
            state.add_error(f"话题选择异常：{e}", ProcessingPhase.TOPIC_SELECTION)
        
        finally:
            duration = time.time() - start_time
            state.record_processing_time(ProcessingPhase.TOPIC_SELECTION, duration)
        
        return state
    
    def create_news_content(self, state: SmartWorkflowState) -> SmartWorkflowState:
        """
        创建新闻内容
        
        Args:
            state: 工作流状态
            
        Returns:
            SmartWorkflowState: 更新后的状态
        """
        start_time = time.time()
        state.update_phase(ProcessingPhase.CONTENT_CREATION, "processing")
        
        try:
            logger.info("Starting content creation")
            
            if not state.selected_news or not state.reference_analysis:
                state.add_error("缺少选中的新闻或参考分析数据", ProcessingPhase.CONTENT_CREATION)
                return state
            
            # 创建内容生成prompt
            content_creation_prompt = self._build_content_creation_prompt(
                state.reference_text,
                state.reference_analysis,
                state.selected_news,
                state.selection_strategy
            )
            
            state.increment_llm_calls("content_creation")
            response = self.safe_llm_call(
                [HumanMessage(content=content_creation_prompt)],
                "Content creation"
            )
            
            if response is None:
                state.add_error("内容创作失败：LLM调用失败", ProcessingPhase.CONTENT_CREATION)
                return state
            
            try:
                creation_result = safe_json_parse(str(response.content))
                if not creation_result:
                    state.add_error("内容创作失败：解析结果为空", ProcessingPhase.CONTENT_CREATION)
                    return state
                
                from core.models.smart_workflow_state import CreatedContent
                state.created_content = CreatedContent(
                    broadcast_title=creation_result.get("broadcast_title", "智能新闻播报"),
                    full_broadcast_text=creation_result.get("full_broadcast_text", ""),
                    broadcast_duration=creation_result.get("broadcast_duration", "未知"),
                    tone_style=creation_result.get("tone_style", "标准"),
                    target_audience=creation_result.get("target_audience", "普通观众"),
                    generated_at=datetime.now().isoformat(),
                    content_metadata=creation_result.get("metadata", {}),
                    quality_score=creation_result.get("quality_score", 0.8),
                    innovation_points=creation_result.get("innovation_points", []),
                    source_attribution=[news.source_name for news in state.selected_news]
                )
                
                state.update_phase(ProcessingPhase.CONTENT_CREATION, "completed")
                logger.info("Content creation completed successfully")
                
            except Exception as e:
                state.add_error(f"内容创作失败：结果处理错误 - {e}", ProcessingPhase.CONTENT_CREATION)
                return state
                
        except Exception as e:
            logger.error(f"Content creation error: {e}")
            state.add_error(f"内容创作异常：{e}", ProcessingPhase.CONTENT_CREATION)
        
        finally:
            duration = time.time() - start_time
            state.record_processing_time(ProcessingPhase.CONTENT_CREATION, duration)
        
        return state
    
    # ========== 复用现有的后续处理节点 ==========
    
    def integrate_post_processing(self, state: SmartWorkflowState) -> SmartWorkflowState:
        """
        整合后处理流程（翻译、润色、验证）
        
        Args:
            state: 工作流状态
            
        Returns:
            SmartWorkflowState: 更新后的状态
        """
        start_time = time.time()
        state.update_phase(ProcessingPhase.POST_PROCESSING, "processing")
        
        try:
            logger.info("Starting integrated post-processing")
            
            if not state.created_content or not state.quality_assessment:
                state.add_error("缺少创作内容或质量评估数据", ProcessingPhase.POST_PROCESSING)
                return state
            
            # 使用智能工作流整合器进行后处理（同步调用异步方法）
            import asyncio
            try:
                final_output, success = asyncio.run(
                    self.workflow_integrator.integrate_with_post_processing(
                        state, state.created_content, state.quality_assessment
                    )
                )
            except RuntimeError:
                # 如果已经在事件循环中，使用同步版本
                final_output, success = self._integrate_post_processing_sync(
                    state, state.created_content, state.quality_assessment
                )
            
            if not success:
                error_msg = final_output.get("error", "后处理整合失败")
                state.add_error(error_msg, ProcessingPhase.POST_PROCESSING)
                return state
            
            # 更新状态
            state.final_output = final_output
            state.update_phase(ProcessingPhase.POST_PROCESSING, "completed")
            logger.info("Integrated post-processing completed successfully")
            
        except Exception as e:
            logger.error(f"Post-processing integration error: {e}")
            state.add_error(f"后处理整合异常：{e}", ProcessingPhase.POST_PROCESSING)
        
        finally:
            duration = time.time() - start_time
            state.record_processing_time(ProcessingPhase.POST_PROCESSING, duration)
        
        return state
    
    def _integrate_post_processing_sync(self, state: SmartWorkflowState, created_content, quality_assessment) -> tuple:
        """
        后处理的同步版本（简化实现）
        """
        try:
            # 构建最终输出
            final_output = {
                "broadcast_title": created_content.broadcast_title,
                "full_broadcast_text": created_content.full_broadcast_text,
                "broadcast_duration": created_content.broadcast_duration,
                "tone_style": created_content.tone_style,
                "target_audience": created_content.target_audience,
                "generated_at": created_content.generated_at,
                "metadata": {
                    "smart_workflow": {
                        "content_creation": {
                            "quality_score": created_content.quality_score,
                            "innovation_points": created_content.innovation_points
                        },
                        "quality_assessment": {
                            "overall_quality": quality_assessment.overall_quality.value,
                            "quality_score": quality_assessment.quality_score,
                            "strengths": quality_assessment.strengths
                        },
                        "post_processing_note": "Synchronous fallback processing applied"
                    }
                }
            }
            return final_output, True
        except Exception as e:
            logger.error(f"Sync post-processing failed: {e}")
            return {"error": str(e)}, False
    
    def translate_news_content(self, state: SmartWorkflowState) -> SmartWorkflowState:
        """翻译新闻内容（已整合到post_processing中，保留用于向后兼容）"""
        logger.warning("translate_news_content is deprecated, using integrated post-processing instead")
        return state
    
    def polish_news_content(self, state: SmartWorkflowState) -> SmartWorkflowState:
        """润色新闻内容（已整合到post_processing中，保留用于向后兼容）"""
        logger.warning("polish_news_content is deprecated, using integrated post-processing instead")
        return state
    
    def validate_content_language(self, state: SmartWorkflowState) -> SmartWorkflowState:
        """验证内容语言（已整合到post_processing中，保留用于向后兼容）"""
        logger.warning("validate_content_language is deprecated, using integrated post-processing instead")
        return state
    
    def format_final_output(self, state: SmartWorkflowState) -> SmartWorkflowState:
        """格式化最终输出"""
        try:
            logger.info("Formatting final output")
            
            if state.created_content:
                state.final_output = {
                    "broadcast_title": state.created_content.broadcast_title,
                    "full_broadcast_text": state.created_content.full_broadcast_text,
                    "broadcast_duration": state.created_content.broadcast_duration,
                    "tone_style": state.created_content.tone_style,
                    "target_audience": state.created_content.target_audience,
                    "generated_at": state.created_content.generated_at,
                    "metadata": {
                        "execution_id": self.execution_id,
                        "processing_statistics": state.get_statistics(),
                        "selected_topics": state.selected_topics,
                        "source_attribution": state.created_content.source_attribution,
                        "workflow_version": "2.0-smart"
                    }
                }
            else:
                # 错误情况下的默认输出
                state.final_output = {
                    "error": state.error or "未知错误",
                    "execution_id": self.execution_id,
                    "metadata": state.get_statistics()
                }
            
            state.update_phase(ProcessingPhase.COMPLETED, "completed")
            logger.info("Final output formatting completed")
            
        except Exception as e:
            logger.error(f"Output formatting error: {e}")
            state.add_error(f"输出格式化异常：{e}")
        
        return state
    
    # ========== 辅助方法 ==========
    
    def _build_reference_analysis_prompt(self, reference_text: str) -> str:
        """构建参考文案分析prompt"""
        return f'''
        深度分析以下参考新闻文案，提取详细特征信息：

        参考文案：
        {reference_text}

        请返回JSON格式分析结果：
        {{
            "core_topics": ["核心话题1", "核心话题2"],
            "key_entities": ["关键人物", "关键机构", "关键地点"],
            "event_types": ["事件类型1", "事件类型2"],
            "geographic_focus": ["地理重点区域"],
            "time_frame": "时间框架（recent/ongoing/historical）",
            "content_depth": "内容深度（breaking/analysis/feature/investigation）",
            "writing_style": "写作风格特征",
            "target_audience": "目标受众层次",
            "key_keywords": ["关键词1", "关键词2", "关键词3"],
            "narrative_angle": "叙述角度（第三人称客观/分析性/故事性等）",
            "information_density": "信息密度（high/medium/low）",
            "content_structure": {{
                "intro_style": "开头风格",
                "development_pattern": "展开模式",
                "conclusion_type": "结尾类型"
            }},
            "confidence_score": 0.9
        }}

        分析要求：
        1. 准确识别文案的核心主题和关键要素
        2. 分析写作特征和风格特点
        3. 提取可用于匹配的关键信息
        4. 评估内容的复杂度和受众定位
        5. 提供分析结果的置信度评估
        '''
    
    def _build_topics_extraction_prompt(self, news_list: List[NewsItem]) -> str:
        """构建话题提取prompt"""
        news_samples = []
        for i, news in enumerate(news_list[:10]):
            news_samples.append(f"[{i}] {news.title} | {news.summary[:100]}...")
        
        return f'''
        分析以下新闻内容，为每条新闻提取核心话题信息：

        新闻列表：
        {chr(10).join(news_samples)}

        请返回JSON格式：
        {{
            "topics": [
                {{
                    "news_index": 0,
                    "main_topic": "核心话题（如：美国大选、AI发展、气候变化等）",
                    "keywords": ["关键词1", "关键词2", "关键词3"],
                    "sub_topics": ["子话题1", "子话题2"],
                    "geographic_scope": "地理范围（如：global/regional/national）",
                    "topic_category": "话题类别（如：politics/technology/health等）",
                    "urgency_level": "紧急程度（low/medium/high）",
                    "complexity_score": 0.7
                }}
            ]
        }}

        要求：
        1. 准确识别每条新闻的核心话题
        2. 提取3-5个最重要的关键词
        3. 识别可能的子话题和地理范围
        4. 评估话题的复杂度和紧急程度
        5. 确保topics数组长度与输入新闻数量一致
        '''
    
    def _perform_simple_clustering(self, news_list: List[NewsItem], topics: List[Dict]) -> Dict:
        """执行简单的聚类算法"""
        clusters = {}
        
        # 简单实现：按主要话题分组
        for i, topic in enumerate(topics):
            if i < len(news_list):
                main_topic = topic.get("main_topic", f"未知话题_{i}")
                if main_topic not in clusters:
                    clusters[main_topic] = {
                        "news_items": [],
                        "keywords": set(),
                        "geographic_scopes": set()
                    }
                
                clusters[main_topic]["news_items"].append(news_list[i])
                clusters[main_topic]["keywords"].update(topic.get("keywords", []))
                clusters[main_topic]["geographic_scopes"].add(topic.get("geographic_scope", "unknown"))
        
        # 转换为最终格式
        final_clusters = {}
        for topic, data in clusters.items():
            final_clusters[topic] = {
                "cluster_name": topic,
                "news_count": len(data["news_items"]),
                "keywords": list(data["keywords"]),
                "geographic_scopes": list(data["geographic_scopes"]),
                "news_items": data["news_items"]
            }
        
        return final_clusters
    
    def _build_cluster_evaluation_prompt(self, reference_analysis, cluster_name: str, cluster_data: Dict) -> str:
        """构建集群评估prompt"""
        return f'''
        计算参考文案与话题集群的相关度：

        【参考文案特征】
        - 核心话题: {getattr(reference_analysis, 'core_topics', [])}
        - 关键实体: {getattr(reference_analysis, 'key_entities', [])}
        - 事件类型: {getattr(reference_analysis, 'event_types', [])}
        - 地理焦点: {getattr(reference_analysis, 'geographic_focus', [])}
        - 关键词: {getattr(reference_analysis, 'key_keywords', [])}

        【话题集群信息】
        集群名称: {cluster_name}
        新闻数量: {cluster_data.get("news_count", 0)}
        关键词: {cluster_data.get("keywords", [])}
        地理范围: {cluster_data.get("geographic_scopes", [])}

        请返回JSON格式的相关度评估：
        {{
            "relevance_score": 0.85,
            "topic_similarity": 0.90,
            "entity_overlap": 0.80,
            "geographic_match": 0.85,
            "content_style_match": 0.75,
            "temporal_relevance": 0.80,
            "matching_reasons": ["具体匹配原因1", "具体匹配原因2"],
            "potential_value": 0.88,
            "recommendation": "strong_match"
        }}

        评估要求：
        1. 综合考虑话题、实体、地理、时间等维度
        2. 提供具体的匹配原因说明
        3. 评估内容的新闻价值和创作潜力
        4. 给出明确的匹配推荐等级（strong_match/moderate_match/weak_match）
        '''
    
    def _build_content_creation_prompt(self, reference_text: str, reference_analysis, selected_news: List[NewsItem], strategy: str) -> str:
        """构建内容创作prompt"""
        news_samples = []
        for news in selected_news[:5]:
            news_samples.append({
                "title": news.title,
                "summary": news.summary[:200],
                "source": news.source_name
            })
        
        return f'''
        基于参考文案深度分析和精选新闻素材，创作高质量新闻内容：

        【参考文案原文】
        {reference_text}

        【参考文案特征分析】
        - 内容风格: {getattr(reference_analysis, 'content_depth', 'standard')}
        - 写作特征: {getattr(reference_analysis, 'writing_style', 'professional')}
        - 受众层次: {getattr(reference_analysis, 'target_audience', 'general')}
        - 核心话题: {getattr(reference_analysis, 'core_topics', [])}

        【精选新闻素材】
        {json.dumps(news_samples, ensure_ascii=False, indent=2)}

        【选题策略】
        {strategy}

        创作要求：
        1. **深度模仿参考文案的写作风格**：
           - 句式结构、段落节奏、表达习惯
           - 专业术语使用、信息密度控制
           - 叙述角度、观点表达方式

        2. **智能内容整合**：
           - 将选中的新闻按逻辑关系重新组织
           - 突出新闻间的内在联系和趋势
           - 保持信息的准确性和完整性

        3. **价值提升**：
           - 提供背景分析和深度解读
           - 加入专业观点和影响评估
           - 确保内容的新闻价值和可读性

        4. **格式要求**：
           返回JSON格式：
           {{
               "broadcast_title": "新闻标题",
               "full_broadcast_text": "完整文案内容",
               "broadcast_duration": "预估时长",
               "tone_style": "内容风格",
               "target_audience": "目标受众",
               "generated_at": "{datetime.now().isoformat()}",
               "metadata": {{
                   "reference_similarity": "与参考文案的相似度评估",
                   "key_innovations": "内容创新点",
                   "quality_score": 0.9
               }},
               "quality_score": 0.9,
               "innovation_points": ["创新点1", "创新点2"]
           }}

        请确保生成的内容既保持了参考文案的精髓，又融合了最新的新闻信息，实现智能化的内容创作。
        '''
    
    def create_workflow_instance(self):
        """创建工作流实例"""
        return self.create_smart_workflow().compile()
    
    async def run_smart_workflow_async(self, reference_text: str, **kwargs) -> Dict[str, Any]:
        """
        运行智能工作流（异步版本）
        
        Args:
            reference_text: 参考文案
            **kwargs: 其他参数
            
        Returns:
            Dict[str, Any]: 工作流执行结果
        """
        try:
            logger.info(f"Starting smart workflow execution - ID: {self.execution_id}")
            
            # 初始化状态
            initial_state = SmartWorkflowState(
                reference_text=reference_text,
                target_language=kwargs.get('target_language', self.language),
                max_news_per_source=kwargs.get('max_news_per_source', 10),
                similarity_threshold=kwargs.get('similarity_threshold', 0.7),
                content_count=kwargs.get('content_count', 3)
            )
            
            # 创建并运行工作流
            app = self.create_workflow_instance()
            
            # 异步流式执行
            async for state_update in app.astream(initial_state, stream_mode="values"):
                yield json.dumps(state_update.model_dump(), ensure_ascii=False, default=str) + "\n"
                
        except Exception as e:
            logger.error(f"Smart workflow execution error: {e}")
            error_result = {
                "error": str(e),
                "execution_id": self.execution_id,
                "timestamp": datetime.now().isoformat()
            }
            yield json.dumps(error_result, ensure_ascii=False) + "\n"
    
    def run_smart_workflow(self, reference_text: str, **kwargs) -> WorkflowResult:
        """
        运行智能工作流（同步版本）
        
        Args:
            reference_text: 参考文案
            **kwargs: 其他参数
            
        Returns:
            WorkflowResult: 工作流执行结果
        """
        start_time = datetime.now()
        
        try:
            logger.info(f"Starting smart workflow execution - ID: {self.execution_id}")
            
            # 初始化状态
            initial_state = SmartWorkflowState(
                reference_text=reference_text,
                target_language=kwargs.get('target_language', self.language),
                max_news_per_source=kwargs.get('max_news_per_source', 10),
                similarity_threshold=kwargs.get('similarity_threshold', 0.7),
                content_count=kwargs.get('content_count', 3)
            )
            
            # 创建并运行工作流
            app = self.create_workflow_instance()
            final_state = app.invoke(initial_state)
            
            # 构建结果
            end_time = datetime.now()
            duration = (end_time - start_time).total_seconds()
            
            # 创建处理指标
            metrics = ProcessingMetrics(
                total_processing_time=duration,
                phase_timings=final_state.processing_time,
                llm_calls_total=sum(final_state.llm_call_counts.values()),
                llm_calls_by_operation=final_state.llm_call_counts,
                total_news_processed=len(final_state.processed_news) if final_state.processed_news else 0,
                clusters_generated=len(final_state.topic_clusters) if final_state.topic_clusters else 0,
                news_selected=len(final_state.selected_news) if final_state.selected_news else 0,
                error_count=1 if final_state.error else 0,
                retry_count=sum(final_state.retry_counts.values())
            )
            
            result = WorkflowResult(
                success=final_state.error is None,
                final_content=final_state.final_output,
                execution_id=self.execution_id,
                start_time=start_time,
                end_time=end_time,
                duration=duration,
                processing_metrics=metrics,
                errors=[final_state.error] if final_state.error else [],
                debug_info=final_state.get_statistics()
            )
            
            logger.info(f"Smart workflow execution completed - Success: {result.success}")
            return result
            
        except Exception as e:
            logger.error(f"Smart workflow execution error: {e}")
            
            end_time = datetime.now()
            duration = (end_time - start_time).total_seconds()
            
            return WorkflowResult(
                success=False,
                execution_id=self.execution_id,
                start_time=start_time,
                end_time=end_time,
                duration=duration,
                processing_metrics=ProcessingMetrics(total_processing_time=duration, error_count=1),
                errors=[str(e)]
            )