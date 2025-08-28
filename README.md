# ComfyUI Digital Human RSS Nodes

数字人RSS新闻播报系统 - ComfyUI节点版本

## 🎯 概述

将Digital Human RSS系统转换为ComfyUI节点架构，支持可视化构建新闻播报生成工作流。

## 📦 节点列表

### 核心处理节点
- **RSS Feed Loader** - RSS数据获取
- **News Analyzer** - 新闻分析  
- **Broadcast Script Generator** - 播报脚本生成
- **Multi-Language Translator** - 多语言翻译
- **Content Polisher** - 内容润色
- **Output Formatter** - 输出格式化

### 辅助配置节点
- **LLM Provider** - LLM提供商配置
- **Reference Script Loader** - 参考脚本加载
- **RSS Source Selector** - RSS源选择

## 🚀 快速开始

### 1. 安装依赖
```bash
pip install -r requirements.txt
```

### 2. 环境配置
设置至少一个LLM提供商的API密钥：
```bash
export OPENAI_API_KEY="your-openai-key"
export ANTHROPIC_API_KEY="your-anthropic-key"  
export GOOGLE_API_KEY="your-google-key"
```

### 3. 基本工作流
```
RSS Source Selector → RSS Feed Loader → News Analyzer
                                           ↓
LLM Provider ────────────────→ Broadcast Script Generator
                                           ↓
Reference Script Loader ────→ Multi-Language Translator
                                           ↓
                              Content Polisher
                                           ↓
                              Output Formatter
```

## 📋 特性

- ✅ 175个预设RSS新闻源
- ✅ 多LLM提供商支持 (OpenAI/Anthropic/Google/DeepSeek/千问)
- ✅ 13种语言翻译
- ✅ 智能内容润色
- ✅ 可视化工作流构建
- ✅ 完整错误处理和重试机制

## 🔧 技术栈

- **ComfyUI**: 可视化节点编辑器
- **LangChain**: LLM应用框架
- **LangGraph**: 工作流框架
- **Pydantic**: 数据验证
- **Feedparser**: RSS解析

## 📁 项目结构

```
ComfyUI_digital_human_rss/
├── __init__.py              # ComfyUI节点注册
├── nodes/                   # 节点实现
├── core/                    # 核心功能模块
├── config/                  # 配置文件
└── requirements.txt         # 依赖包
```

## 🛠️ 开发

### 测试
```bash
python test_nodes.py
```

### 添加新节点
1. 在`nodes/`目录创建新节点文件
2. 继承`BaseDigitalHumanNode`基类
3. 在`__init__.py`中注册节点

## 📄 许可证

MIT License

## 🤝 贡献

欢迎提交Issue和Pull Request！