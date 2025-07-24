import os
import json
import re
import aiohttp
import asyncio
from typing import Optional
import time


# API配置
API_ENDPOINT = f"http://localhost:9999/api/digital_human/run"
pull_task_url = "http://localhost:8889/v1/rss/get_link"


def get_script_text():
    """
    返回脚本文案字符串的模板方法。
    """
    return """So the White House today has been arguing that the US strikes on Iran's nuclear facilities were targeted, that this is about ending Iran's nuclear program, not about regime change. But just moments ago, President Trump posted on social media, quote, it's not politically correct to use the term regime change, but if the current Iranian regime is unable to make Iran great again, why wouldn't there be a regime change? Now?
The strikes overnight were a huge gamble. President Trump has vowed to end wars, not to get involved in them. But at the same time, he's long said that Iran cannot have a nuclear weapon. The extent to which that was achieved remains to be seen. But this is what we do know about what's being called Operation Midnight Hammer. This was highly complex. This was a high risk mission. It involved decoys. It took months of planning according to the department of defense, as the US military was positioning assets in the region, the military used B2 bombers to drop 30,000 pound bunker busting bombs u
Now, remember that on Thursday, Trump had said that he was going to give himself two weeks to make the decision, but then the strikes happen just two days later. Behind the scenes, the president had still been trying to pursue a diplomatic solution as the Pentagon was preparing for these strikes. In fact, we're told by US officials that Trump and Turkey's president had tried to organize a meeting between US and Iranian officials in Istanbul, but those plans fell through because the Supreme leader went into hiding and couldn't be reached to approve the meeting. So that never.
So the question here as to what extent the damage was actually done, President Trump said that the nuclear facilities irons were obliterated. But Israeli sources have told us that the goal was to degrade, not to destroy. I spoke to some experts and including to former Pentagon and CIA official Mick Mulroy, who tells me that the US military operation, quote, likely set back the Iranian nuclear weapons program by two to five years based on the type and amount of munitions used. But noted that we do need to see the full battlefield assessment to really determine exactly how much the degradatio
Now, the big question, of course, is what happens next? Iran has vowed retaliation. The question is, did this US military operation end this conflict? Did it start another one? Or did it escalate the existing one?
""" 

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
        