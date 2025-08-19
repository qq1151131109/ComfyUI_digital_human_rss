from langchain_openai import ChatOpenAI
from langchain_core.messages import HumanMessage, SystemMessage
import time
import threading
import re
from langchain_google_vertexai import ChatVertexAI

# 假设你的SGLang服务在30000端口运行
SGLANG_SERVER_URL = "http://103.231.86.157:30000/v1"
MODEL_NAME = "Qwen/Qwen3-32B" # 确保这里与你SGLang加载的模型名称一致

def run_basic_chat():
    print(f"Connecting to SGLang server at: {SGLANG_SERVER_URL}")
    print(f"Using model: {MODEL_NAME}")

    # 初始化LangChain的ChatOpenAI模型
    # base_url 指向你的SGLang服务地址
    # api_key="EMPTY" 因为SGLang通常不需要真正的API Key
    # temperature 控制模型输出的随机性，0表示最确定性
    # max_tokens_to_sample (或max_tokens) 控制生成文本的最大长度
    llm = ChatVertexAI(
    model="gemini-2.5-flash",   # 也可以选 gemini-1.5-pro
    temperature=0.3
    )

    messages = [
        SystemMessage(content="你是一个简洁的AI助手,直接回答用户的问题,不要包含任何思考过程或额外的解释。"),
        HumanMessage(content="列举3个国家及其首都。"),
    ]

    print("\nSending prompt to model...")
    start_time = time.time()
    response = llm.invoke(messages) # 使用 invoke 调用模型
    end_time = time.time()

    print("\n--- Model Response ---")
    print(response.content)
    print("\n----------------------")
    print(f"响应时间: {end_time - start_time:.2f} 秒")

def pressure_test(thread_count=10):
    times = []
    questions = [
        "中国的首都是哪里？",
        "世界上最高的山峰是什么？",
        "请列举三种常见的编程语言。",
        "太阳系中最大的行星是什么？",
        "水的化学式是什么？",
        "世界上人口最多的国家是哪个？",
        "请说出三种常见的水果。",
        "人类首次登月是哪一年？",
        # ... 继续自动生成 ...
    ]
    # 自动补齐剩余问题
    def worker(idx):
        start = time.time()
        llm = ChatVertexAI(
            model="gemini-2.5-flash",   # 也可以选 gemini-1.5-pro
            temperature=0.3
        )
        question = questions[idx % len(questions)]
        messages = [
            SystemMessage(content="你是一个简洁的AI助手,直接回答用户的问题,不要包含任何思考过程或额外的解释。"),
            HumanMessage(content=question),
        ]
        response = llm.invoke(messages)
        end = time.time()
        # 确保response.content为字符串
        content = response.content
        if isinstance(content, list):
            content = " ".join(str(x) for x in content)
        elif not isinstance(content, str):
            content = str(content)
        # 去除<think>...</think>内容
        content = re.sub(r"<think>.*?</think>", "", content, flags=re.DOTALL)
        print(f"线程{idx+1} 问题: {question}\n响应: {content.strip()}\n用时: {end - start:.2f} 秒\n")
        times.append(end - start)

    threads = []
    for i in range(thread_count):
        t = threading.Thread(target=worker, args=(i,))
        threads.append(t)
        t.start()

    for t in threads:
        t.join()

    print(f"\n并发数: {thread_count}")
    print(f"平均响应时间: {sum(times)/len(times):.2f} 秒")
    print(f"最快响应: {min(times):.2f} 秒")
    print(f"最慢响应: {max(times):.2f} 秒")

if __name__ == "__main__":
    # run_basic_chat()  # 注释掉单次调用
    pressure_test(thread_count=1)  # 10为并发数，可自行调整