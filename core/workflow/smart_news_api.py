#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Smart News API Handler
智能新闻API处理器 - 用于API层的工作流执行
"""
import json
import asyncio
from datetime import datetime
from typing import Dict, Any, AsyncGenerator

from core.logger.logger_config import get_logger
from core.workflow.smart_news_workflow import SmartNewsWorkflow
from core.models.smart_workflow_state import SmartWorkflowState

logger = get_logger("smart_news_api")


async def run_smart_news_workflow_async(
    reference_text: str,
    target_language: str = "Chinese",
    max_news_sources: int = 20,
    quality_threshold: float = 0.7,
    content_preferences: Dict[str, Any] = None,
    task_id: str = None
) -> AsyncGenerator[str, None]:
    """
    异步执行智能新闻工作流
    
    Args:
        reference_text: 参考文案
        target_language: 目标语言
        max_news_sources: 最大新闻源数量
        quality_threshold: 质量阈值
        content_preferences: 内容偏好
        task_id: 任务ID
        
    Yields:
        str: JSON格式的状态更新
    """
    if not reference_text:
        yield json.dumps({
            "task_id": task_id,
            "status": "error",
            "error": "参考文案不能为空",
            "timestamp": datetime.now().isoformat()
        }, ensure_ascii=False) + "\n"
        return
    
    try:
        logger.info(f"Starting smart workflow for task {task_id}")
        
        # 创建工作流实例
        workflow = SmartNewsWorkflow(
            language=target_language,
            retry_config="default"
        )
        
        # 创建初始状态
        initial_state = SmartWorkflowState(
            reference_text=reference_text,
            target_language=target_language,
            task_id=task_id or "unknown",
            max_news_sources=max_news_sources,
            quality_threshold=quality_threshold,
            content_preferences=content_preferences or {}
        )
        
        # 编译工作流
        app = workflow.create_smart_workflow().compile()
        
        # 发送开始状态
        yield json.dumps({
            "task_id": task_id,
            "status": "started",
            "message": "智能新闻工作流已启动",
            "timestamp": datetime.now().isoformat(),
            "workflow_config": {
                "target_language": target_language,
                "max_news_sources": max_news_sources,
                "quality_threshold": quality_threshold
            }
        }, ensure_ascii=False) + "\n"
        
        # 执行工作流并流式输出状态
        last_phase = None
        async for state in app.astream(initial_state):
            try:
                current_phase = getattr(state, 'current_phase', 'unknown')
                phase_status = getattr(state, 'phase_status', {})
                progress = getattr(state, 'progress_percentage', 0)
                error = getattr(state, 'error', None)
                
                # 构建状态更新
                status_update = {
                    "task_id": task_id,
                    "timestamp": datetime.now().isoformat(),
                    "status": "error" if error else "processing",
                    "current_phase": current_phase,
                    "progress": progress,
                    "phase_status": phase_status
                }
                
                # 添加错误信息
                if error:
                    status_update["error"] = error
                
                # 添加阶段变化信息
                if current_phase != last_phase:
                    status_update["phase_changed"] = True
                    status_update["message"] = _get_phase_message(current_phase)
                    last_phase = current_phase
                
                # 添加详细状态信息
                if hasattr(state, 'reference_analysis') and state.reference_analysis:
                    status_update["analysis_preview"] = {
                        "core_topics": state.reference_analysis.core_topics[:3],
                        "target_audience": state.reference_analysis.target_audience
                    }
                
                if hasattr(state, 'all_news_raw') and state.all_news_raw:
                    status_update["news_count"] = len(state.all_news_raw)
                
                if hasattr(state, 'topic_clusters') and state.topic_clusters:
                    status_update["clusters_count"] = len(state.topic_clusters)
                
                if hasattr(state, 'selected_news') and state.selected_news:
                    status_update["selected_news_count"] = len(state.selected_news)
                
                # 如果有最终输出，标记完成
                if hasattr(state, 'final_output') and state.final_output and not error:
                    status_update["status"] = "completed"
                    status_update["result"] = state.final_output
                    status_update["statistics"] = state.get_statistics()
                    status_update["message"] = "智能新闻创作完成"
                
                yield json.dumps(status_update, ensure_ascii=False) + "\n"
                
                # 如果完成或出错，退出循环
                if status_update["status"] in ["completed", "error"]:
                    break
                
                # 添加小延时
                await asyncio.sleep(0.1)
                
            except Exception as e:
                logger.error(f"Error processing state update: {e}")
                yield json.dumps({
                    "task_id": task_id,
                    "status": "error",
                    "error": f"处理状态更新时出错：{str(e)}",
                    "timestamp": datetime.now().isoformat()
                }, ensure_ascii=False) + "\n"
                break
        
        logger.info(f"Smart workflow completed for task {task_id}")
        
    except Exception as e:
        logger.error(f"Smart workflow error for task {task_id}: {e}")
        yield json.dumps({
            "task_id": task_id,
            "status": "error",
            "error": f"工作流执行异常：{str(e)}",
            "timestamp": datetime.now().isoformat()
        }, ensure_ascii=False) + "\n"


def _get_phase_message(phase: str) -> str:
    """
    获取阶段对应的用户友好消息
    
    Args:
        phase: 处理阶段
        
    Returns:
        str: 阶段消息
    """
    phase_messages = {
        "init": "初始化工作流",
        "reference_analysis": "分析参考文案特征",
        "rss_parsing": "解析RSS新闻源",
        "content_preprocessing": "预处理新闻内容",
        "topic_clustering": "智能话题聚类分析",
        "cluster_evaluation": "评估话题集群质量",
        "topic_selection": "智能选择相关话题",
        "content_creation": "创作高质量新闻内容",
        "post_processing": "执行翻译润色和验证",
        "translation": "翻译到目标语言",
        "polishing": "内容润色优化",
        "validation": "语言质量验证",
        "formatting": "格式化最终输出",
        "completed": "工作流程完成",
        "error": "处理过程中出现错误"
    }
    
    return phase_messages.get(phase, f"执行阶段：{phase}")


async def analyze_reference_content_async(
    reference_text: str,
    analysis_depth: str = "comprehensive"
) -> Dict[str, Any]:
    """
    异步分析参考内容
    
    Args:
        reference_text: 参考文案
        analysis_depth: 分析深度
        
    Returns:
        Dict[str, Any]: 分析结果
    """
    try:
        logger.info("Starting async reference content analysis")
        
        # 创建工作流实例（仅用于分析）
        workflow = SmartNewsWorkflow()
        
        # 执行参考文案分析
        analysis_result, confidence = await workflow.reference_analyzer.comprehensive_analysis(
            reference_text
        )
        
        return {
            "status": "success",
            "analysis_result": {
                "core_topics": analysis_result.core_topics,
                "key_entities": analysis_result.key_entities,
                "event_types": analysis_result.event_types,
                "geographic_focus": analysis_result.geographic_focus,
                "time_frame": analysis_result.time_frame,
                "content_depth": analysis_result.content_depth,
                "writing_style": analysis_result.writing_style,
                "target_audience": analysis_result.target_audience,
                "key_keywords": analysis_result.key_keywords,
                "narrative_angle": analysis_result.narrative_angle,
                "information_density": analysis_result.information_density,
                "content_structure": analysis_result.content_structure
            },
            "confidence": confidence,
            "timestamp": datetime.now().isoformat()
        }
        
    except Exception as e:
        logger.error(f"Async reference analysis failed: {e}")
        return {
            "status": "error",
            "error": str(e),
            "timestamp": datetime.now().isoformat()
        }