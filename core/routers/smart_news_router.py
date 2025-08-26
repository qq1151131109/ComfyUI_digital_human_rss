#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Smart News API Router
智能新闻API路由 - 提供基于LLM的智能新闻创作服务
"""
import json
import uuid
import asyncio
from datetime import datetime
from typing import Optional, List, Dict, Any

from fastapi import APIRouter, HTTPException, BackgroundTasks
from fastapi.responses import StreamingResponse, JSONResponse
from pydantic import BaseModel, Field, ConfigDict, validator
from core.logger.logger_config import get_logger
from core.workflow.smart_news_workflow import SmartNewsWorkflow
from core.workflow.smart_news_api import run_smart_news_workflow_async, analyze_reference_content_async
from core.models.smart_workflow_state import SmartWorkflowState

logger = get_logger("smart_news_router")

router = APIRouter(prefix="/api/smart_news", tags=["smart_news"])


class SmartNewsRequest(BaseModel):
    """智能新闻请求模型"""
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "reference_text": "今日国际新闻焦点集中在全球经济发展态势上。据最新统计数据显示，主要经济体GDP增长率呈现积极向好趋势...",
                "target_language": "Chinese",
                "max_news_sources": 20,
                "quality_threshold": 0.7,
                "content_preferences": {
                    "preferred_categories": ["International News", "Technology", "Business & Finance"],
                    "content_style": "professional",
                    "target_audience": "educated_professionals"
                }
            }
        }
    )
    
    reference_text: str = Field(
        description="参考文案，用于分析内容风格和主题方向",
        min_length=100,
        max_length=10000
    )
    target_language: str = Field(
        default="Chinese",
        description="目标语言：Chinese, English, Japanese, German, French, Spanish, Korean等"
    )
    max_news_sources: int = Field(
        default=20,
        description="最大RSS源数量限制",
        ge=5,
        le=50
    )
    quality_threshold: float = Field(
        default=0.7,
        description="内容质量阈值",
        ge=0.3,
        le=1.0
    )
    content_preferences: Optional[Dict[str, Any]] = Field(
        default=None,
        description="内容偏好设置"
    )
    
    @validator("target_language")
    def validate_language(cls, v):
        supported_languages = [
            "Chinese", "English", "Japanese", "German", "French", 
            "Spanish", "Korean", "Arabic", "Russian", "Dutch", 
            "Italian", "Polish", "Portuguese"
        ]
        if v not in supported_languages:
            raise ValueError(f"Language {v} not supported. Supported: {supported_languages}")
        return v


class SmartNewsAnalysisRequest(BaseModel):
    """智能新闻分析请求模型（仅分析，不创作）"""
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "reference_text": "今日国际新闻焦点集中在全球经济发展态势上...",
                "analysis_depth": "comprehensive"
            }
        }
    )
    
    reference_text: str = Field(
        description="待分析的参考文案",
        min_length=50,
        max_length=10000
    )
    analysis_depth: str = Field(
        default="comprehensive",
        description="分析深度：basic, standard, comprehensive, expert"
    )


class SmartNewsStatusRequest(BaseModel):
    """智能新闻状态查询请求模型"""
    task_id: str = Field(description="任务ID")


# ==================== API路由实现 ====================

@router.post("/create", 
             summary="智能新闻创作",
             description="基于参考文案和RSS新闻源，使用LLM智能创作新闻内容")
async def create_smart_news(request: SmartNewsRequest):
    """
    智能新闻创作主接口
    
    流程：
    1. 分析参考文案特征
    2. 解析所有RSS源获取最新新闻
    3. LLM驱动的主题聚类
    4. 智能选题匹配
    5. 高质量内容创作
    6. 多语言翻译和润色
    """
    try:
        # 生成任务ID
        task_id = str(uuid.uuid4())
        logger.info(f"Starting smart news creation task: {task_id}")
        
        # 创建流式响应生成器
        async def generate_streaming_response():
            """生成流式响应"""
            async for response_line in run_smart_news_workflow_async(
                reference_text=request.reference_text,
                target_language=request.target_language,
                max_news_sources=request.max_news_sources,
                quality_threshold=request.quality_threshold,
                content_preferences=request.content_preferences,
                task_id=task_id
            ):
                yield f"data: {response_line}\n"
        
        return StreamingResponse(
            generate_streaming_response(),
            media_type="text/event-stream",
            headers={
                "Cache-Control": "no-cache",
                "Connection": "keep-alive",
                "X-Task-ID": task_id
            }
        )
        
    except Exception as e:
        logger.error(f"Smart news creation failed: {e}")
        raise HTTPException(status_code=500, detail=f"创作失败：{str(e)}")


@router.post("/analyze", 
             summary="参考文案分析",
             description="深度分析参考文案的风格、主题、结构等特征")
async def analyze_reference_content(request: SmartNewsAnalysisRequest):
    """
    参考文案分析接口
    
    提供独立的文案分析功能，不进行完整的新闻创作流程
    """
    try:
        logger.info(f"Starting reference content analysis")
        
        # 执行参考文案分析
        analysis_data = await analyze_reference_content_async(
            request.reference_text,
            request.analysis_depth
        )
        
        if analysis_data["status"] != "success":
            raise HTTPException(status_code=500, detail=analysis_data.get("error", "分析失败"))
        
        analysis_result = analysis_data["analysis_result"]
        confidence = analysis_data["confidence"]
        
        return JSONResponse({
            "status": "success",
            "timestamp": datetime.now().isoformat(),
            "analysis_result": {
                "core_topics": analysis_result.core_topics,
                "key_entities": analysis_result.key_entities,
                "content_depth": analysis_result.content_depth,
                "writing_style": analysis_result.writing_style,
                "target_audience": analysis_result.target_audience,
                "geographic_focus": analysis_result.geographic_focus,
                "narrative_angle": analysis_result.narrative_angle,
                "key_keywords": analysis_result.key_keywords,
                "content_structure": analysis_result.content_structure
            },
            "analysis_confidence": confidence,
            "recommendations": _generate_content_recommendations(analysis_result)
        })
        
    except Exception as e:
        logger.error(f"Reference analysis failed: {e}")
        raise HTTPException(status_code=500, detail=f"分析失败：{str(e)}")


@router.get("/sources/status",
           summary="RSS源状态检查",
           description="检查RSS源的可用性和统计信息")
async def check_rss_sources_status():
    """
    RSS源状态检查接口
    
    返回当前配置的RSS源的健康状态和统计信息
    """
    try:
        from core.workflow.rss_parser import ComprehensiveRSSParser
        
        # 创建RSS解析器
        parser = ComprehensiveRSSParser()
        
        # 获取源统计信息
        source_stats = parser.get_source_statistics()
        
        # 执行快速健康检查（解析少量源进行测试）
        test_news, test_stats = parser.parse_all_sources(max_sources=5, max_workers=3)
        
        return JSONResponse({
            "status": "success",
            "timestamp": datetime.now().isoformat(),
            "source_statistics": source_stats,
            "health_check": {
                "test_sources_attempted": test_stats["total_sources"],
                "test_sources_successful": test_stats["successful_sources"],
                "test_success_rate": test_stats["success_rate"],
                "test_news_found": test_stats["total_news_found"],
                "average_response_time": test_stats["average_time_per_source"]
            },
            "category_breakdown": test_stats["category_breakdown"]
        })
        
    except Exception as e:
        logger.error(f"RSS sources status check failed: {e}")
        raise HTTPException(status_code=500, detail=f"检查失败：{str(e)}")


@router.get("/templates",
           summary="获取参考模板",
           description="获取可用的参考文案模板")
async def get_reference_templates():
    """
    获取参考模板接口
    
    返回预置的参考文案模板，帮助用户快速开始
    """
    try:
        # 加载参考脚本配置
        import os
        config_file = "config/reference_scripts.json"
        
        templates = {}
        if os.path.exists(config_file):
            with open(config_file, 'r', encoding='utf-8') as f:
                reference_configs = json.load(f)
            
            for style, config in reference_configs.items():
                templates[style] = {
                    "name": config.get("name", style),
                    "description": config.get("description", ""),
                    "content_preview": config.get("content", "")[:200] + "...",
                    "style_features": config.get("style_features", []),
                    "recommended_for": config.get("recommended_for", [])
                }
        
        return JSONResponse({
            "status": "success",
            "timestamp": datetime.now().isoformat(),
            "available_templates": templates,
            "usage_note": "选择合适的模板作为reference_text，或者使用自己的文案"
        })
        
    except Exception as e:
        logger.error(f"Get templates failed: {e}")
        raise HTTPException(status_code=500, detail=f"获取模板失败：{str(e)}")


@router.get("/health",
           summary="服务健康检查",
           description="检查智能新闻服务的健康状态")
async def health_check():
    """
    服务健康检查接口
    """
    try:
        # 测试LLM连接
        workflow = SmartNewsWorkflow()
        
        # 简单的LLM测试
        test_prompt = "请回答：1+1=?"
        response = workflow.safe_llm_call(
            [{"role": "user", "content": test_prompt}],
            "Health check test"
        )
        
        llm_status = "healthy" if response else "unhealthy"
        
        return JSONResponse({
            "status": "healthy",
            "timestamp": datetime.now().isoformat(),
            "service_name": "Smart News API",
            "version": "1.0.0",
            "components": {
                "llm_service": llm_status,
                "rss_parser": "healthy",
                "workflow_engine": "healthy"
            }
        })
        
    except Exception as e:
        logger.error(f"Health check failed: {e}")
        return JSONResponse(
            status_code=503,
            content={
                "status": "unhealthy",
                "timestamp": datetime.now().isoformat(),
                "error": str(e)
            }
        )


# ==================== 辅助函数 ====================

def _generate_content_recommendations(analysis_result) -> List[str]:
    """
    根据分析结果生成内容推荐
    
    Args:
        analysis_result: 分析结果
        
    Returns:
        List[str]: 推荐建议列表
    """
    recommendations = []
    
    # 基于内容深度的推荐
    if analysis_result.content_depth == "shallow":
        recommendations.append("建议增加更多深度分析和背景信息")
    elif analysis_result.content_depth == "deep":
        recommendations.append("内容深度适中，适合专业受众")
    
    # 基于写作风格的推荐
    if "formal" in analysis_result.writing_style.lower():
        recommendations.append("正式写作风格，适合权威新闻发布")
    elif "casual" in analysis_result.writing_style.lower():
        recommendations.append("轻松风格，适合大众媒体传播")
    
    # 基于目标受众的推荐
    if "专业" in analysis_result.target_audience:
        recommendations.append("针对专业受众，可以使用更多行业术语")
    elif "大众" in analysis_result.target_audience:
        recommendations.append("面向大众受众，建议简化专业概念")
    
    # 基于核心主题的推荐
    if len(analysis_result.core_topics) > 3:
        recommendations.append("主题较多，建议集中在2-3个核心话题上")
    elif len(analysis_result.core_topics) < 2:
        recommendations.append("主题相对单一，可以考虑增加相关话题的广度")
    
    return recommendations if recommendations else ["参考文案分析完成，具有良好的结构和内容质量"]