import os
from langchain_core.prompts import PromptTemplate
from langchain_google_vertexai import ChatVertexAI

def test_langchain_gemini():
    """
    一个使用 LangChain 调用 Gemini API 的完整测试脚本。
    """
    try:
        # 确认 GOOGLE_APPLICATION_CREDENTIALS 环境变量已设置
        #if not os.environ.get('GOOGLE_APPLICATION_CREDENTIALS'):
        #    print("错误: GOOGLE_APPLICATION_CREDENTIALS 环境变量未设置。")
        #    print("请执行 'export GOOGLE_APPLICATION_CREDENTIALS=\"/path/to/your/key.json\"' 后重试。")
        #    return
            
        print("正在初始化 LangChain 模型...")
        # 初始化 ChatVertexAI 模型
        # 确保你的 Google Cloud 项目 ID 和模型名称正确
        chat = ChatVertexAI(
            model_name="gemini-2.5-flash",
            project_id="gen-lang-client-0941817167"
        )

        print("正在创建提示模板...")
        # 创建一个简单的提示模板
        prompt = PromptTemplate.from_template("用一句话回答以下问题: {question}")
        
        # 将提示和模型连接成一个链
        chain = prompt | chat
        
        question = "地球的卫星是什么？"
        print(f"正在向 Gemini 模型提问: '{question}'")

        # 调用链并获取响应
        response = chain.invoke({"question": question})
        
        # 打印响应
        print("\nGemini 的响应:")
        print(response.content)

        print("\n\n测试完成。如果看到正确的答案，说明 LangChain 配置成功。")
    
    except Exception as e:
        print("\n测试失败。以下是详细错误信息:")
        print(e)

if __name__ == "__main__":
    test_langchain_gemini()