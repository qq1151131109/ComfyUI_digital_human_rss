# Digital Human RSS News Broadcast System

一个基于LangGraph和FastAPI构建的数字人新闻播报系统，能够自动获取RSS新闻源并生成符合不同播报风格的新闻脚本。

## 🌟 核心特性

- 🔄 **自动RSS获取**: 支持多种RSS新闻源自动抓取和解析
- 🧠 **AI驱动内容生成**: 基于LLM生成高质量新闻播报脚本
- 🎭 **多种播报风格**: 支持默认、正式、对话式、突发新闻四种风格
- 🌍 **多语言支持**: 支持13种语言的新闻播报脚本生成
- 🔧 **智能重试机制**: 内置配额感知的重试和错误处理机制
- ⚡ **流式API响应**: 基于FastAPI的异步流式API接口
- 📊 **详细元数据**: 完整的生成过程元数据和统计信息
- 🔍 **新闻时效性检查**: 自动过滤过期新闻，确保内容新鲜度
- ✨ **内容润色和优化**: 自动优化播报文本的流畅度和可读性

## 📋 参考播报风格

系统支持以下四种参考文案风格，每种风格都有独特的播报特点：

1. **默认风格 (default)** - 标准新闻广播风格，平衡专业性和可读性
2. **正式风格 (formal)** - 权威、正式的新闻播报风格，适合严肃新闻
3. **对话风格 (conversational)** - 轻松、对话式的播报风格，更贴近观众
4. **突发新闻风格 (breaking)** - 紧急突发新闻的播报风格，强调紧迫性

## 🚀 快速开始

### 环境要求

- Python 3.8+
- 配置相应的LLM API密钥（支持OpenAI、Anthropic、Google等）

### 安装依赖

```bash
pip install -r requirements.txt
```

### 1. 启动Web服务

```bash
# 默认启动在9101端口
python main.py

# 指定端口启动
python main.py --port 8080
```

### 2. API调用示例

```python
import requests
import json

# API请求
url = "http://localhost:9101/api/digital_human/run"
data = {
    "rss_url": "https://www.theguardian.com/world/rss",
    "source_name": "The Guardian - World News",
    "reference_script": "你的参考播报脚本...",
    "language": "Chinese"
}

response = requests.post(url, json=data, stream=True)
for line in response.iter_lines():
    if line:
        print(line.decode('utf-8'))
```

### 3. 直接使用工作流

```python
from core.workflow.digital_human_workflow import EnhancedDigitalHumanWorkflow

# 创建工作流实例
workflow = EnhancedDigitalHumanWorkflow(
    language="English",
    reference_style="default"
)

# 运行工作流
result = workflow.run_workflow(
    rss_url="https://www.theguardian.com/world/rss",
    source_name="The Guardian - World News"
)
```

## ⚙️ 配置说明

### 参考文案配置

参考文案配置文件：`config/reference_scripts.json`

支持的配置选项：
- 修改现有播报风格的文案内容
- 添加新的自定义播报风格
- 调整各风格的语调和播报方式

### RSS新闻源配置

新闻源配置文件：`config/rss.json`

包含以下分类的新闻源（共175个新闻源）：
- **国际新闻** (74个源) - 包括BBC、CNN、卫报、路透社等主要国际媒体
- **国防安全** (12个源) - 专业军事和安全相关媒体
- **太空探索** (12个源) - NASA、太空相关科技媒体
- **健康医学** (5个源) - 医学和健康相关新闻
- **游戏娱乐** (18个源) - 游戏行业媒体
- **书籍文学** (9个源) - 文学和出版相关
- **电影** (10个源) - 电影行业媒体
- **科技综合** (18个源) - 科技行业主流媒体
- **教育** (8个源) - 教育行业媒体
- **美国政治** (8个源) - 美国政治相关媒体
- **人工智能** (9个源) - AI领域专业媒体
- **股市投资** (6个源) - 金融投资相关媒体
- **汽车行业** (11个源) - 汽车和交通相关媒体
- **法律政策** (4个源) - 法律和政策相关媒体
- **科学综合** (11个源) - 科学研究和科普媒体

## 📤 输出格式

生成的新闻播报脚本包含以下完整字段：

```json
{
  "broadcast_title": "广播标题",
  "full_broadcast_text": "完整的播报脚本内容",
  "broadcast_duration": "预计播报时长（如：5-7分钟）",
  "tone_style": "播报风格和语调描述",
  "target_audience": "目标受众群体",
  "generated_at": "生成时间戳",
  "metadata": {
    "source_name": "新闻源名称",
    "rss_url": "RSS源地址",
    "news_count": "处理的新闻数量",
    "generation_time": "生成时间",
    "workflow_version": "工作流版本",
    "retry_stats": "重试统计信息"
  }
}
```

## 🎯 支持的语言

系统支持以下13种语言的新闻播报脚本生成：
- **English** (英语)
- **Chinese** (中文)
- **Japanese** (日语)
- **German** (德语)
- **French** (法语)
- **Spanish** (西班牙语)
- **Korean** (韩语)
- **Arabic** (阿拉伯语)
- **Russian** (俄语)
- **Dutch** (荷兰语)
- **Italian** (意大利语)
- **Polish** (波兰语)
- **Portuguese** (葡萄牙语)

## 📁 项目结构

```
digital_human_rss-1/
├── main.py                   # FastAPI主服务入口
├── langgraph.json            # LangGraph配置文件
├── requirements.txt          # Python依赖包
├── env.sh                   # 环境变量配置
├── config/                  # 配置文件目录
│   ├── rss.json             # RSS新闻源配置(175个源)
│   └── reference_scripts.json # 参考播报文案配置(4种风格)
├── core/                    # 核心业务逻辑
│   ├── workflow/            # LangGraph工作流
│   │   ├── digital_human_workflow.py    # 主工作流程
│   │   └── quota_retry_manager.py       # 配额重试管理
│   ├── routers/             # FastAPI路由
│   │   └── digital_human_router.py      # 数字人API路由
│   ├── prompt/              # AI提示模板
│   │   └── prompt_template.py           # 提示词模板
│   ├── script/              # 脚本模板
│   │   └── template_script.py           # 默认脚本模板
│   ├── utils/               # 工具函数
│   │   └── utils.py         # 通用工具函数
│   └── logger/              # 日志系统
│       └── logger_config.py # 日志配置
├── rss_batch/               # 批量处理工具
│   └── rss_script_utils_network.py      # 网络批处理工具
└── tests/                   # 测试文件
    ├── test_*.py            # 各种功能测试
    └── 123.py               # 测试文件
```

## 🔧 技术栈

### 核心框架
- **LangGraph**: 基于图的AI工作流框架
- **FastAPI**: 现代高性能Web框架
- **LangChain**: LLM应用开发框架

### 主要依赖
- **feedparser**: RSS源解析
- **pydantic**: 数据验证和设置管理
- **uvicorn**: ASGI服务器
- **python-dateutil**: 日期时间处理

### AI服务支持
- **langchain-openai**: OpenAI GPT系列
- **langchain-anthropic**: Anthropic Claude系列  
- **langchain-google-genai**: Google Gemini系列

## 🔄 工作流程

1. **RSS获取** → 2. **新闻解析** → 3. **时效性检查** → 4. **内容摘要** → 5. **脚本生成** → 6. **语言翻译** → 7. **内容润色** → 8. **语言验证** → 9. **输出格式化**

## 🚦 API接口

### 主要端点
- `GET /` - 服务健康检查
- `POST /api/digital_human/run` - 运行新闻播报脚本生成

### 请求参数
```json
{
  "rss_url": "RSS源地址",
  "source_name": "新闻源名称", 
  "reference_script": "参考播报脚本",
  "language": "目标语言"
}
```

## 📄 许可证

MIT License
