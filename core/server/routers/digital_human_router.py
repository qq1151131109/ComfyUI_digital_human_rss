from cgitb import text
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field, ConfigDict
from typing import Optional, Annotated
import sys
import os
import asyncio

# 保证可以导入 core 目录下的模块
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '../../..')))
from core.workflow.digital_human_workflow import run_digital_human_workflow_async

router = APIRouter(prefix="/api/digital_human", tags=["digital_human"])

# 定义文本类型别名
TextContent = Annotated[str, Field(description="文本内容", min_length=1, max_length=10000)]
URLText = Annotated[str, Field(description="URL 地址", pattern=r"^https?://.*")]
LongText = Annotated[str, Field(description="长文本内容", min_length=1, max_length=50000)]

class DigitalHumanRequest(BaseModel):
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "rss_url": "https://www.euronews.com/rss",
                "source_name": "Euronews",
                "reference_script": "这是一个参考文案示例，用于指导生成新闻播报脚本的风格和内容..."
            }
        }
    )
    
    rss_url: URLText = Field(description="RSS 源地址")
    source_name: str = Field(description="新闻源名称")
    reference_script: LongText = Field(
        description="参考文案文本，用于指导生成新闻播报脚本的风格和内容"
    )

@router.post("/run")
async def run_digital_human(req: DigitalHumanRequest):
    """
    运行数字人新闻播报工作流
    
    Args:
        req: 请求参数
            - rss_url: RSS 源地址
            - source_name: 新闻源名称  
            - reference_script: 参考文案文本（用于指导生成新闻播报脚本的风格和内容）
    
    Returns:
        生成的新闻播报脚本和相关信息
    """
    try:
        result = await run_digital_human_workflow_async(
            rss_url=req.rss_url,
            source_name=req.source_name,
            reference_script=req.reference_script
        )
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e)) 