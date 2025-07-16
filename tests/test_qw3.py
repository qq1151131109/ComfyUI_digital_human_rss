from langchain_openai import ChatOpenAI
from langchain_core.messages import HumanMessage, SystemMessage
import time
import threading
import re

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
    llm = ChatOpenAI(
        base_url=SGLANG_SERVER_URL,
        api_key=None,
        model=MODEL_NAME,
        temperature=0,
        # max_tokens=200  # 删除或改为正确参数名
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
        "中国的国宝动物是什么？",
        "世界上最长的河流是哪一条？",
        "请列举三种常见的交通工具。",
        "世界上面积最大的国家是哪个？",
        "请说出三种常见的乐器。",
        "地球上最深的海沟叫什么？",
        "请列举三种常见的编程框架。",
        "世界上最小的哺乳动物是什么？",
        "请说出三种常见的蔬菜。",
        "中国四大发明有哪些？",
        "世界上最古老的大学是哪所？",
        "请列举三种常见的运动项目。",
        "世界上最高的建筑物是什么？",
        "请说出三种常见的家用电器。",
        "中国最长的河流是哪一条？",
        "请列举三种常见的操作系统。",
        "世界上最深的湖泊是哪个？",
        "请说出三种常见的鸟类。",
        "中国的国花是什么？",
        "请列举三种常见的数据库。",
        "世界上最大的沙漠是哪个？",
        "请说出三种常见的狗的品种。",
        "中国的传统节日有哪些？",
        "请列举三种常见的浏览器。",
        "世界上最长的山脉是哪一条？",
        "请说出三种常见的猫的品种。",
        "中国的第一部诗歌总集是什么？",
        "请列举三种常见的编程语言用途。",
        "世界上最古老的文字是哪种？",
        "请说出三种常见的茶叶种类。",
        "中国的四大名著有哪些？",
        "请列举三种常见的云服务平台。",
        "世界上最大的岛屿是哪个？",
        "请说出三种常见的鱼类。",
        "中国的最高山峰是什么？",
        "请列举三种常见的文件压缩格式。",
        "世界上最冷的地方是哪里？",
        "请说出三种常见的花卉。",
        "中国的第一位女皇帝是谁？",
        "请列举三种常见的加密算法。",
        "世界上最热的沙漠是哪个？",
        "请说出三种常见的树木。",
        "中国的国鸟是什么？",
        "请列举三种常见的图像格式。",
        "世界上最大的海洋是哪个？",
        "请说出三种常见的昆虫。",
        "中国的第一部小说是什么？",
        "请列举三种常见的搜索引擎。",
        "世界上最古老的城市是哪个？",
        "请说出三种常见的饮料。",
        "中国的第一部字典是什么？",
        "请列举三种常见的编程范式。",
        "世界上最深的洞穴是哪个？",
        "请说出三种常见的矿物。",
        "中国的第一部历史书是什么？",
        "请列举三种常见的网络协议。",
        "世界上最大的动物是什么？",
        "请说出三种常见的哺乳动物。",
        "中国的第一部兵书是什么？",
        "请列举三种常见的文件系统。",
        "世界上最古老的桥梁是哪个？",
        "请说出三种常见的金属元素。",
        "中国的第一部医学书是什么？",
        "请列举三种常见的人工智能应用。",
        "世界上最高的瀑布是哪个？",
        "请说出三种常见的纺织品。",
        "中国的第一部字书是什么？",
        "请列举三种常见的机器学习算法。",
        "世界上最大的湖泊是哪个？",
        "请说出三种常见的建筑风格。",
        "中国的第一部诗经是什么？",
        "请列举三种常见的深度学习框架。",
        "世界上最古老的雕塑是哪个？",
        "请说出三种常见的绘画流派。",
        "中国的第一部词典是什么？",
        "请列举三种常见的自然语言处理任务。",
        "世界上最古老的乐器是哪个？",
        "请说出三种常见的舞蹈类型。",
        "中国的第一部小说集是什么？",
        "请列举三种常见的推荐系统算法。",
        "世界上最大的火山是哪个？",
        "请说出三种常见的摄影风格。",
        "中国的第一部散文集是什么？",
        "请列举三种常见的区块链应用。",
        "世界上最古老的宗教是哪个？",
        "请说出三种常见的哲学流派。",
        "中国的第一部戏曲是什么？",
        "请列举三种常见的操作系统内核。",
        "世界上最大的动物园是哪个？",
        "请说出三种常见的乐器演奏方式。",
        "中国的第一部绘画作品是什么？",
        "请列举三种常见的图像识别应用。",
        # ... 继续自动生成 ...
    ]
    # 自动补齐剩余问题
    for i in range(100, 1000):
        questions.append(f"请简要介绍一个有趣的知识点（问题{i+1}）。")

    def worker(idx):
        start = time.time()
        llm = ChatOpenAI(
            base_url=SGLANG_SERVER_URL,
            api_key=None,
            model=MODEL_NAME,
            temperature=0,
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
    pressure_test(thread_count=1000)  # 10为并发数，可自行调整