import os
import sys
import io
from fastapi import FastAPI
import argparse
from fastapi.responses import JSONResponse
from core.routers import digital_human_router
from core.routers import smart_news_router

# 保证stdout和stderr为utf-8，防止日志乱码
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")
sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding="utf-8")

app = FastAPI()

# 注册路由
app.include_router(digital_human_router.router)
app.include_router(smart_news_router.router)

@app.get("/")
def root():
    return JSONResponse({
        "msg": "Digital Human RSS 智能新闻服务已启动",
        "version": "2.0",
        "services": {
            "digital_human": {
                "description": "传统数字人新闻播报工作流",
                "endpoints": [
                    "/api/digital_human/run"
                ]
            },
            "smart_news": {
                "description": "基于LLM的智能新闻创作系统",
                "endpoints": [
                    "/api/smart_news/create",
                    "/api/smart_news/analyze", 
                    "/api/smart_news/sources/status",
                    "/api/smart_news/templates",
                    "/api/smart_news/health"
                ]
            }
        },
        "docs": "/docs",
        "redoc": "/redoc"
    })

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument('--port', type=int, default=9101, help='服务端口')
    args = parser.parse_args()
    import uvicorn
    print(f"🌟服务启动，端口: {args.port}")
    uvicorn.run("main:app", host="0.0.0.0", port=args.port, reload=True)
