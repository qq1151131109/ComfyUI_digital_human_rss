import os
import sys
import io
from fastapi import FastAPI
import argparse
from fastapi.responses import JSONResponse
from core.routers import digital_human_router

# 保证stdout和stderr为utf-8，防止日志乱码
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")
sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding="utf-8")

app = FastAPI()

# 注册数字人路由
app.include_router(digital_human_router.router)

@app.get("/")
def root():
    return JSONResponse({"msg": "Digital Human RSS 服务已启动"})

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument('--port', type=int, default=9999, help='服务端口')
    args = parser.parse_args()
    import uvicorn
    print(f"🌟服务启动，端口: {args.port}")
    uvicorn.run("main:app", host="127.0.0.1", port=args.port, reload=True)
