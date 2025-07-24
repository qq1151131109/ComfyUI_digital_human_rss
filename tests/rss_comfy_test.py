import os
import json
import re
import aiohttp
import asyncio
from typing import Optional
from core.script.template_script import get_script_text
import time


# API配置
API_ENDPOINT = f"http://localhost:9999/api/digital_human/run"
pull_task_url = "http://localhost:8889/v1/rss/get_link"


async def call_digital_human_api(
    link: str,
    name: str,
    reference_script: str = "",
    language: str = "Chinese",
    timeout: int = 300
) -> Optional[dict]:
    """
    通过API调用数字人工作流,直接传递source字典
    """
    payload = {
        "rss_url": link,
        "source_name": name,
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
                    print(f"API调用失败: {response.status} - {error_text}")
                    return None
    except asyncio.TimeoutError:
        print(f"API调用超时: {payload['source_name']}")
        return None
    except Exception as e:
        print(f"API调用异常: {payload['source_name']} - {e}")
        return None

async def pull_task():
    async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=300)) as session:
        async with session.get(pull_task_url) as response:
            if response.status == 200:
                result = await response.json()
                return result
            else:
                print(f"Pull task failed: {response.status}")
                return None


async def handle_category(task, base_dir):
    if not task:
        print("Warning: got None task, skip.")
        return
    category = task.get("params", {}).get("category", "unknown")
    link = task.get("link", None)
    name = task.get("params", {}).get("name", "unknown")
    language = "english"
    result_file = os.path.join(base_dir, category, f"broadcast_script_{name}.json")
    print(f"Handle category -----------  : {link} - {name}")
    result = await call_digital_human_api(link, name, reference_script=get_script_text(), language=language)
    if result and isinstance(result, dict):
        os.makedirs(os.path.dirname(result_file), exist_ok=True)
        with open(result_file, 'w', encoding='utf-8') as f:
            json.dump(result, f, ensure_ascii=False, indent=2)
        print(f"Workflow output saved to: {result_file}")
    else:
        print(f"Generation failed: {name} - {result}")


async def producer(queue, num_consumers, timeout=3):
    while True:
        task = await pull_task()
        if task:
            try:
                await asyncio.wait_for(queue.put(task), timeout=timeout)
            except asyncio.TimeoutError:
                print(f"队列已满，{timeout}秒未能放入任务，超时处理")
                time.sleep(5)
        else:
            break
    # 通知所有消费者结束
    for _ in range(num_consumers):
        await queue.put(None)

async def consumer(queue, base_dir, timeout=3):
    while True:
        try:
            task = await asyncio.wait_for(queue.get(), timeout=timeout)
        except asyncio.TimeoutError:
            print(f"队列{timeout}秒无任务，超时退出/处理")
            time.sleep(5)
            continue
        if task is None:
            print("No task, break consumer")
            break
        else:
            await handle_category(task, base_dir)

async def parse_and_save_rss_by_category_async(base_dir: str, max_concurrency: int = 3, timeout: int = 30):
    queue = asyncio.Queue(maxsize=10)  # 100只是缓冲区大小，可以根据实际情况调整
    producer_task = asyncio.create_task(producer(queue, num_consumers=max_concurrency, timeout=timeout))
    consumer_tasks = [asyncio.create_task(consumer(queue, base_dir, timeout)) for _ in range(max_concurrency)]
    await producer_task
    await asyncio.gather(*consumer_tasks)
    print(f"All tasks saved to {base_dir}")


if __name__ == "__main__":
    # 示例：使用API方式处理RSS
    async def main():
        # 使用API方式处理RSS
        await parse_and_save_rss_by_category_async(base_dir="./rss_by_category",max_concurrency=30, timeout=30)
    asyncio.run(main())
        