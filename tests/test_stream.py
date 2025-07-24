import asyncio
import re
import httpx
import json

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

async def stream_client(idx, rss_url, source_name):
    url = "http://localhost:9999/api/digital_human/run"
    payload = {
        "rss_url": rss_url,
        "source_name": source_name,
        "reference_script": get_script_text(),
        "language": "Chinese"
    }
    headers = {"Content-Type": "application/json"}

    async with httpx.AsyncClient(timeout=None) as client:
        async with client.stream("POST", url, json=payload, headers=headers) as response:
            async for line in response.aiter_lines():
                if line:
                    try:
                        data = json.loads(line)
                        if "final_output" in data:
                            return data
                    except Exception as e:
                        print("解析失败：", e, "原始行：", line)
async def main():
    # 读取 config/rss.json
    with open("config/rss.json", "r", encoding="utf-8") as f:
        rss_dict = json.load(f)

    # 收集前5个链接
    rss_list = []
    for category, feeds in rss_dict.items():
        for feed in feeds:
            rss_list.append({"name": feed["name"], "link": feed["link"]})
            if len(rss_list) >= 5:
                break
        if len(rss_list) >= 5:
            break

    tasks = [
        stream_client(idx, rss["link"], rss["name"])
        for idx, rss in enumerate(rss_list)
    ]
    all_results = await asyncio.gather(*tasks)
    # all_results 是一个列表，每个元素是一个 stream_client 的返回值
    for result in all_results:
        if result is not None:
            print(result["final_output"])
        else:
            print("result is None")
if __name__ == "__main__":
    asyncio.run(main())