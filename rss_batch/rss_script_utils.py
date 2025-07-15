import os
import json
from typing import Optional
from core.workflow.digital_human_workflow import run_digital_human_workflow_async
import logging
import asyncio

logger = logging.getLogger(__name__)


async def parse_and_save_rss_by_category_async(category: str, rss_json_path: str = "config/rss.json", 
                                 base_dir: str = "rss_by_category", language: str = "English", 
                                 retry_config: str = "default", workflow=None, max_concurrency: int = 2):
    """Parse RSS by category and save results (async version)"""
    with open(rss_json_path, 'r', encoding='utf-8') as f:
        rss_data = json.load(f)
    
    if category not in rss_data:
        print(f"Category '{category}' does not exist in rss.json")
        return
    
    sources = rss_data[category]

    async def handle_source(source):
        name = source.get("name", "unknown")
        link = source.get("link", "")
        dir_path = os.path.join(base_dir, category, name)
        os.makedirs(dir_path, exist_ok=True)
        result = await run_digital_human_workflow_async(link, name)
        result_file = os.path.join(dir_path, f"broadcast_script_{name}.json")
        if result and isinstance(result, dict) and not result.get("error"):
            final_output = result.get("final_output", {})
            if final_output:  # 只有有数据才保存
                with open(result_file, 'w', encoding='utf-8') as f:
                    json.dump(final_output, f, ensure_ascii=False, indent=2)
                print(f"Workflow output saved to: {result_file}")
            else:
                print(f"No data to save for: {name}")
        else:
            error_msg = result.get("error") if result else "Unknown error"
            print(f"Generation failed: {name} - {error_msg}")

    semaphore = asyncio.Semaphore(max_concurrency)  # Limit max concurrency to configurable value

    async def handle_source_with_semaphore(source):
        async with semaphore:
            await handle_source(source)

    await asyncio.gather(*(handle_source_with_semaphore(source) for source in sources))
    print(f"Saved {len(sources)} sources to {os.path.join(base_dir, category)} directory")

async def batch_generate_and_save_scripts_async(rss_json_path: str = "config/rss.json", base_dir: str = "rss_by_category",
                                   categories: Optional[list] = None, skip_existing: bool = True,
                                   language: str = "English", retry_config: str = "default", max_concurrency: int = 2):
    """Batch generate and save scripts (async version)"""
    with open(rss_json_path, 'r', encoding='utf-8') as f:
        rss_data = json.load(f)
    all_categories = list(rss_data.keys())
    if categories is not None:
        target_categories = [c for c in categories if c in all_categories]
    else:
        target_categories = all_categories
    total = sum(len(rss_data[c]) for c in target_categories)
    count = 0
    semaphore = asyncio.Semaphore(max_concurrency)  # Limit max concurrency to configurable value
    tasks = []
    for category in target_categories:
        sources = rss_data[category]
        for source in sources:
            count += 1
            name = source.get("name", "unknown")
            url = source.get("link", "")
            dir_path = os.path.join(base_dir, category, name)
            os.makedirs(dir_path, exist_ok=True)
            result_file = os.path.join(dir_path, f"broadcast_script_{name}.json")

            async def handle_source(category, name, url, dir_path, result_file, count, total):
                print(f"[{count}/{total}] Processing: {category}/{name}")
                try:
                    result = await run_digital_human_workflow_async(url, name)
                    if result and isinstance(result, dict) and not result.get("error"):
                        final_output = result.get("final_output", {})
                        if final_output:  # 只有有数据才保存
                            with open(result_file, 'w', encoding='utf-8') as f:
                                json.dump(final_output, f, ensure_ascii=False, indent=2)
                            print(f"Saved to: {result_file}")
                        else:
                            print(f"No data to save for: {category}/{name}")
                    else:
                        error_msg = result.get("error") if result else "Unknown error"
                        print(f"Failed: {category}/{name} - {error_msg}")
                except Exception as e:
                    print(f"Exception: {category}/{name} - {e}")

            async def handle_source_with_semaphore(category, name, url, dir_path, result_file, count, total):
                async with semaphore:
                    await handle_source(category, name, url, dir_path, result_file, count, total)

            tasks.append(handle_source_with_semaphore(category, name, url, dir_path, result_file, count, total))
    await asyncio.gather(*tasks)

if __name__ == "__main__":
    # Async main entry example
    asyncio.run(parse_and_save_rss_by_category_async("International News", rss_json_path="config/rss.json", max_concurrency=1))
    # asyncio.run(batch_generate_and_save_scripts_async(rss_json_path="config/rss.json", base_dir="rss_by_category", categories=["International News"], skip_existing=True, language="Chinese", max_concurrency=2))