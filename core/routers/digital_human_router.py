from cgitb import text
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field, ConfigDict
from typing import Optional, Annotated
from core.workflow.digital_human_workflow import run_digital_human_workflow_async
from core.script.template_script import get_script_text
from fastapi.responses import Response, StreamingResponse

router = APIRouter(prefix="/api/digital_human", tags=["digital_human"])

# Define text type aliases
TextContent = Annotated[str, Field(description="Text content", min_length=1, max_length=10000)]
URLText = Annotated[str, Field(description="URL address", pattern=r"^https?://.*")]
LongText = Annotated[str, Field(description="Long text content", min_length=1, max_length=50000)]

class DigitalHumanRequest(BaseModel):
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "rss_url": "https://www.euronews.com/rss",
                "source_name": "Euronews",
                "reference_script": get_script_text(),
                "language": "English"
            }
        }
    )
    
    rss_url: URLText = Field(description="RSS feed address")
    source_name: str = Field(description="News source name")
    reference_script: LongText = Field(
        description="Reference script text, used to guide the style and content of the generated news broadcast script"
    )
    language: str = Field(
        default="English",
        description="Target language support: English, Chinese, Japanese, German, French, Spanish, Korean, Arabic, Russian, Dutch, Italian, Polish, Portuguese"
    )

@router.post("/run")
async def run_digital_human(req: DigitalHumanRequest):
    """
    Run the digital human news broadcast workflow
    
    Args:
        req: Request parameters
            - rss_url: RSS feed address
            - source_name: News source name  
            - reference_script: Reference script text (used to guide the style and content of the generated news broadcast script)
    
    Returns:
        The generated news broadcast script and related information
    """
    try:
        return StreamingResponse(
            run_digital_human_workflow_async(
                rss_url=req.rss_url,
                source_name=req.source_name,
                reference_script=req.reference_script,
                language=req.language
            ),
            media_type="text/event-stream"
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e)) 