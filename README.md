# Digital Human RSS News Broadcast System

一个基于RSS源的数字人新闻播报系统，支持多种参考文案风格。

## 功能特性

- 🔄 自动获取RSS新闻源
- 📰 智能新闻内容解析和摘要
- 🎭 多种参考文案风格支持
- 🌍 多语言支持
- 🔄 自动重试和错误处理
- 📊 详细的元数据记录

## 参考文案风格

系统支持以下四种参考文案风格：

1. **默认风格 (default)** - 标准新闻广播风格
2. **正式风格 (formal)** - 正式、权威的新闻播报风格  
3. **对话风格 (conversational)** - 轻松、对话式的新闻播报风格
4. **突发新闻风格 (breaking)** - 突发新闻的紧急播报风格

## 快速开始

### 基本使用

```python
from core.workflow.digital_human_workflow import EnhancedDigitalHumanWorkflow

# 创建默认风格的工作流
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

### 使用不同参考风格

```python
# 正式风格
workflow = EnhancedDigitalHumanWorkflow(reference_style="formal")
result = workflow.run_workflow(rss_url, source_name, "formal")

# 对话风格
workflow = EnhancedDigitalHumanWorkflow(reference_style="conversational")
result = workflow.run_workflow(rss_url, source_name, "conversational")

# 突发新闻风格
workflow = EnhancedDigitalHumanWorkflow(reference_style="breaking")
result = workflow.run_workflow(rss_url, source_name, "breaking")
```

## 配置

### 参考文案配置

参考文案配置位于 `config/reference_scripts.json`，您可以：

- 修改现有风格的文案内容
- 添加新的参考风格
- 调整文案的语调和方法

### RSS源配置

RSS源配置位于 `config/rss.json`，包含多个新闻源的分类配置。

## 输出格式

生成的广播脚本包含以下字段：

- `broadcast_title`: 广播标题
- `full_broadcast_text`: 完整的广播脚本内容
- `broadcast_duration`: 预计播报时长
- `tone_style`: 播报风格和语调
- `target_audience`: 目标受众
- `generated_at`: 生成时间
- `metadata`: 元数据信息

## 示例

运行测试脚本：

```bash
python test_reference_script.py
```

查看使用示例：

```bash
python example_usage.py
```

## 项目结构

```
digital_human_rss/
├── config/
│   ├── rss.json              # RSS源配置
│   └── reference_scripts.json # 参考文案配置
├── core/
│   ├── workflow/             # 工作流核心
│   ├── prompt/              # 提示模板
│   ├── utils/               # 工具函数
│   └── logger/              # 日志配置
├── tests/                   # 测试文件
├── example_usage.py         # 使用示例
└── test_reference_script.py # 测试脚本
```

## 依赖

- Python 3.8+
- langchain
- langgraph
- feedparser
- pydantic

## 许可证

MIT License
