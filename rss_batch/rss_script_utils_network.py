import os
import json
import aiohttp
import asyncio
from typing import Optional
import logging

from core.script.template_script import get_script_text

logger = logging.getLogger(__name__)

# API配置
API_BASE_URL = "http://localhost:8000"
API_ENDPOINT = f"{API_BASE_URL}/api/digital_human/run"

async def call_digital_human_api(
    source: dict,
    reference_script: str = "",
    language: str = "Chinese",
    timeout: int = 300
) -> Optional[dict]:
    """
    通过API调用数字人工作流,直接传递source字典
    """
    payload = {
        "rss_url": source.get("link", ""),
        "source_name": source.get("name", "unknown"),
        "reference_script": reference_script,
        "language": language
    }
    try:
        timeout_config = aiohttp.ClientTimeout(total=timeout)
        async with aiohttp.ClientSession(timeout=timeout_config) as session:
            async with session.post(API_ENDPOINT, json=payload) as response:
                if response.status == 200:
                    result = await response.json()
                    return result
                else:
                    error_text = await response.text()
                    logger.error(f"API调用失败: {response.status} - {error_text}")
                    return None
    except asyncio.TimeoutError:
        logger.error(f"API调用超时: {payload['source_name']}")
        return None
    except Exception as e:
        logger.error(f"API调用异常: {payload['source_name']} - {e}")
        return None

async def parse_and_save_rss_by_category_async(
    category: str,
    rss_json_path: str = "config/rss.json",
    base_dir: str = "rss_by_category",
    language: str = "Chinese",
    max_concurrency: int = 2
):
    """按类别解析并保存RSS(仅API方式,参数优化)"""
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
            dir_path = os.path.join(base_dir, category, name)
            os.makedirs(dir_path, exist_ok=True)
            result = await call_digital_human_api(source, reference_script=get_script_text(), language=language)
            result_file = os.path.join(dir_path, f"broadcast_script_{name}.json")
            if result and isinstance(result, dict):
                if result:
                    with open(result_file, 'w', encoding='utf-8') as f:
                        json.dump(result, f, ensure_ascii=False, indent=2)
                    print(f"Workflow output saved to: {result_file}")
                else:
                    print(f"No data to save for: {name}")
            else:
                print(f"Generation failed: {name} - {result}")
    await asyncio.gather(*(handle_source_with_semaphore(source) for source in sources))
    print(f"Saved {len(sources)} sources to {os.path.join(base_dir, category)} directory")

async def batch_generate_and_save_scripts_async(
    rss_json_path: str = "config/rss.json",
    base_dir: str = "rss_by_category",
    categories: Optional[list] = None,
    language: str = "English",
    max_concurrency: int = 2
):
    """
    批量生成并保存脚本(只用API方式)
    读取rss.json,遍历所有类别和源,通过API生成并保存结果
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
            dir_path = os.path.join(base_dir, category, name)
            os.makedirs(dir_path, exist_ok=True)
            result_file = os.path.join(dir_path, f"broadcast_script_{name}.json")
            async def handle_source_with_semaphore(category, source, result_file, count, total):
                async with semaphore:
                    print(f"[{count}/{total}] Processing: {category}/{source.get('name', 'unknown')}")
                    try:
                        # 只用API方式
                        result = await call_digital_human_api(source, reference_script=get_script_text(), language=language)
                        if result and isinstance(result, dict):
                            if result:
                                with open(result_file, 'w', encoding='utf-8') as f:
                                    json.dump(result, f, ensure_ascii=False, indent=2)
                                print(f"Saved to: {result_file}")
                            else:
                                print(f"No data to save for: {category}/{name}")
                        else:
                            print(f"Failed: {category}/{name} - {result}")
                    except Exception as e:
                        print(f"Exception: {category}/{name} - {e}")
            tasks.append(handle_source_with_semaphore(category, source, result_file, count, total))
    await asyncio.gather(*tasks)




if __name__ == "__main__":
    # 示例：使用API方式处理RSS
    async def main():
        # 使用API方式处理RSS
        await parse_and_save_rss_by_category_async(
            "International News", 
            rss_json_path="config/rss.json", 
            max_concurrency=10,
            language="Chinese"
        )
    asyncio.run(main())
        