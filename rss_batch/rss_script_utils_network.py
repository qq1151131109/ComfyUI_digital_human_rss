import os
import json
import asyncio
import logging
import httpx
from typing import Optional

from core.script.template_script import get_script_text

logger = logging.getLogger(__name__)

# API配置
API_BASE_URL = "http://localhost:9999"
API_ENDPOINT = f"{API_BASE_URL}/api/digital_human/run"

async def call_digital_human_api_stream(
    source: dict,
    reference_script: str = "",
    language: str = "Chinese",
    timeout: int = 300
) -> Optional[dict]:
    """
    通过API流式调用数字人工作流, 直接传递source字典
    """
    url = API_ENDPOINT
    payload = {
        "rss_url": source.get("link", ""),
        "source_name": source.get("name", "unknown"),
        "reference_script": reference_script,
        "language": language
    }
    headers = {"Content-Type": "application/json"}
    try:
        async with httpx.AsyncClient(timeout=timeout) as client:
            async with client.stream("POST", url, json=payload, headers=headers) as response:
                async for line in response.aiter_lines():
                    if line:
                        try:
                            data = json.loads(line)
                            if "final_output" in data:
                                return data
                        except Exception as e:
                            logger.error(f"解析失败: {e}, 原始行: {line}")
        return None
    except asyncio.TimeoutError:
        logger.error(f"API调用超时: {payload['source_name']}")
        return None
    except Exception as e:
        logger.error(f"API调用异常: {payload['source_name']} - {e}")
        return None

async def parse_and_save_rss_by_category_streaming(
    category: str,
    rss_json_path: str = "config/rss.json",
    base_dir: str = "rss_by_category",
    language: str = "Chinese",
    max_concurrency: int = 2
):
    """按类别解析并保存RSS(流式并发方式)"""
    with open(rss_json_path, 'r', encoding='utf-8') as f:
        rss_data = json.load(f)
    if category not in rss_data:
        print(f"Category '{category}' does not exist in rss.json")
        return
    sources = rss_data[category]
    semaphore = asyncio.Semaphore(max_concurrency)
    async def handle_source_with_semaphore(source):
        async with semaphore:
            name = source.get("name", "unknown")
            result_file = os.path.join(base_dir, category, name, f"broadcast_script_{name}.json")
            result = await call_digital_human_api_stream(source, reference_script=get_script_text(), language=language)
            if result and isinstance(result, dict):
                os.makedirs(os.path.dirname(result_file), exist_ok=True)
                with open(result_file, 'w', encoding='utf-8') as f:
                    json.dump(result["final_output"], f, ensure_ascii=False, indent=2)
                print(f"Workflow output saved to: {result_file}")
            else:
                print(f"Generation failed: {name} - {result}")
    await asyncio.gather(*(handle_source_with_semaphore(source) for source in sources))
    print(f"Saved {len(sources)} sources to {os.path.join(base_dir, category)} directory")

async def batch_generate_and_save_scripts_streaming(
    rss_json_path: str = "config/rss.json",
    base_dir: str = "rss_by_category",
    categories: Optional[list] = None,
    language: str = "English",
    max_concurrency: int = 2
):
    """
    批量生成并保存脚本(流式并发方式)
    读取rss.json,遍历所有类别和源,通过API流式生成并保存结果
    """
    with open(rss_json_path, 'r', encoding='utf-8') as f:
        rss_data = json.load(f)
    all_categories = list(rss_data.keys())
    target_categories = [c for c in (categories or all_categories) if c in all_categories]
    total = sum(len(rss_data[c]) for c in target_categories)
    count = 0
    semaphore = asyncio.Semaphore(max_concurrency)
    tasks = []
    for category in target_categories:
        sources = rss_data[category]
        for source in sources:
            count += 1
            name = source.get("name", "unknown")
            result_file = os.path.join(base_dir, category, name, f"broadcast_script_{name}.json")
            async def handle_source_with_semaphore(category, source, result_file, count, total):
                async with semaphore:
                    print(f"[{count}/{total}] Processing: {category}/{source.get('name', 'unknown')}")
                    try:
                        result = await call_digital_human_api_stream(source, reference_script=get_script_text(), language=language)
                        if result and isinstance(result, dict):
                            os.makedirs(os.path.dirname(result_file), exist_ok=True)
                            with open(result_file, 'w', encoding='utf-8') as f:
                                json.dump(result["final_output"], f, ensure_ascii=False, indent=2)
                            print(f"Saved to: {result_file}")
                        else:
                            print(f"Failed: {category}/{name} - {result}")
                    except Exception as e:
                        print(f"Exception: {category}/{name} - {e}")
            tasks.append(handle_source_with_semaphore(category, source, result_file, count, total))
    await asyncio.gather(*tasks)


if __name__ == "__main__":
    # 示例：使用API流式方式处理RSS
    async def main():
        await parse_and_save_rss_by_category_streaming(
            "International News", 
            rss_json_path="config/rss.json", 
            max_concurrency=3,
            language="Chinese"
        )
    asyncio.run(main())
        