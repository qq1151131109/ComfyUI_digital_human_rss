# 数字人RSS新闻播报系统 - 工作流程图

## 📋 系统架构总览

```mermaid
graph TB
    subgraph "API层"
        API[FastAPI服务<br/>main.py:9101]
        Router[Digital Human Router<br/>/api/digital_human/run]
    end
    
    subgraph "LangGraph工作流引擎"
        WF[EnhancedDigitalHumanWorkflow<br/>基于LangGraph StateGraph]
    end
    
    subgraph "多LLM Provider支持"
        Primary[Google Vertex AI<br/>gemini-2.5-flash]
        Fallback1[Google Generative AI]
        Fallback2[OpenAI GPT]
    end
    
    subgraph "配置管理"
        RSS[175个RSS源<br/>config/rss.json]
        RefScript[4种参考脚本风格<br/>config/reference_scripts.json]
        Retry[4种重试策略<br/>quota_retry_manager.py]
    end
    
    API --> Router
    Router --> WF
    WF --> Primary
    Primary -.-> Fallback1
    Fallback1 -.-> Fallback2
    WF --> RSS
    WF --> RefScript
    WF --> Retry
```

## 🔄 核心工作流程（9步处理管道）

```mermaid
graph TD
    Start([开始]) --> Step1[1. RSS获取<br/>fetch_rss_data]
    Step1 --> Step2[2. 新闻解析<br/>parse_news_content]
    Step2 --> Step3[3. 时效性检查<br/>check_news_freshness]
    
    Step3 --> Fresh{新闻是否新鲜?<br/>< 10天}
    Fresh -->|否| Stale[提前结束<br/>输出"无新鲜新闻"]
    Fresh -->|是| Step4[4. 内容摘要<br/>analyze_news_summary]
    
    Step4 --> Step5[5. 脚本生成<br/>generate_broadcast_script]
    Step5 --> Step6[6. 语言翻译<br/>translate_script]
    
    Step6 --> Step7[7. 内容润色<br/>polish_broadcast_text]
    Step7 --> WordCheck{英文字数检查<br/>≤250词?}
    WordCheck -->|否| PolishRetry{润色重试<br/>< 3次?}
    PolishRetry -->|是| Step7
    PolishRetry -->|否| Step8[8. 语言验证<br/>detect_language]
    WordCheck -->|是| Step8
    
    Step8 --> LangCheck{语言匹配?}
    LangCheck -->|否| LangRetry{重试检查<br/>< 3次?}
    LangRetry -->|是| Step6
    LangRetry -->|否| Step9[9. 输出格式化<br/>format_final_output]
    LangCheck -->|是| Step9
    
    Step9 --> End([结束])
    Stale --> End
    
    style Step1 fill:#e1f5fe
    style Step2 fill:#e8f5e8
    style Step3 fill:#fff3e0
    style Step4 fill:#f3e5f5
    style Step5 fill:#e0f2f1
    style Step6 fill:#fce4ec
    style Step7 fill:#f1f8e9
    style Step8 fill:#e8eaf6
    style Step9 fill:#fff8e1
```

## 🏗️ 详细技术架构

### 1. 状态管理（WorkflowState）
```mermaid
classDiagram
    class WorkflowState {
        +str rss_url
        +str source_name
        +Optional~str~ raw_xml
        +Optional~List[Dict]~ news_list
        +Optional~str~ news_summary
        +Optional~List[str]~ key_topics
        +Optional~str~ sentiment_analysis
        +Optional~str~ broadcast_script
        +Optional~str~ reference_script
        +Optional~str~ reference_style
        +Optional~Dict~ final_output
        +Optional~str~ error
        +Optional~int~ lang_check_attempts
        +str language
        +Optional~int~ polish_attempts
    }
```

### 2. 多Provider LLM集成
```mermaid
graph LR
    subgraph "QuotaAwareWorkflow"
        QRM[QuotaRetryManager<br/>智能配额管理]
        SafeLLM[safe_llm_call<br/>安全调用封装]
    end
    
    subgraph "LLM Providers"
        Vertex[Google Vertex AI<br/>gemini-2.5-flash<br/>主力Provider]
        GenAI[Google Generative AI<br/>gemini-2.5-flash<br/>备用Provider]
        OpenAI[OpenAI GPT<br/>gpt-4o-mini<br/>最终备用]
    end
    
    subgraph "重试策略"
        Default[default: 5次重试, 2s基础延迟]
        Conservative[conservative: 3次重试, 5s延迟]
        Aggressive[aggressive: 8次重试, 1s延迟]
        QuotaEx[quota_exceeded: 2次重试, 5分钟延迟]
    end
    
    QRM --> Default
    QRM --> Conservative
    QRM --> Aggressive
    QRM --> QuotaEx
    SafeLLM --> Vertex
    Vertex -.fallback.-> GenAI
    GenAI -.fallback.-> OpenAI
```

### 3. 参考脚本系统
```mermaid
graph TD
    subgraph "参考脚本配置"
        Default[default: 标准新闻广播风格<br/>复杂政治新闻示例]
        Formal[formal: 正式权威风格<br/>官方播报示例]
        Conversational[conversational: 对话式风格<br/>轻松互动示例]
        Breaking[breaking: 突发新闻风格<br/>紧急播报示例]
    end
    
    subgraph "脚本匹配逻辑"
        Analyze[分析参考脚本内容]
        Style[提取风格特征]
        Generate[生成符合风格的新闻脚本]
        WordLimit[英文250词限制控制]
    end
    
    Default --> Analyze
    Formal --> Analyze
    Conversational --> Analyze
    Breaking --> Analyze
    Analyze --> Style
    Style --> Generate
    Generate --> WordLimit
```

## 🔄 关键节点详细说明

### RSS数据获取与解析
- **数据源**: 175个分类RSS源（15个类别）
- **解析工具**: feedparser
- **内容清理**: 自定义clean_text_content函数
- **超时处理**: 30秒HTTP超时，3次重试

### 时效性检查机制
- **时效标准**: 可配置天数（默认10天）
- **早期终止**: 无新鲜新闻时提前结束流程
- **优雅处理**: 返回结构化的"无新鲜新闻"响应

### LLM调用与重试策略
- **智能Provider切换**: Vertex AI → Generative AI → OpenAI
- **配额感知重试**: 检测429错误，自动延长等待时间
- **指数退避**: 可配置的退避算法，支持随机抖动

### 多语言支持
- **支持语言**: 13种语言（英文、中文、日文等）
- **翻译验证**: 自动检测目标语言匹配度
- **重试机制**: 最多3次翻译重试

### 内容润色与字数控制
- **英文限制**: 250词上限（可通过环境变量配置）
- **智能润色**: 保持事实准确性的前提下优化表达
- **循环控制**: 最多3次润色重试

## 📊 监控与统计

### 重试统计
- request_count: 总请求数
- quota_exceeded_count: 配额超限次数
- 各Provider使用情况
- 平均响应时间

### 工作流元数据
- source_name: 新闻源名称
- news_count: 处理的新闻数量  
- generation_time: 生成时间戳
- workflow_version: 工作流版本
- retry_stats: 重试统计信息

## 🚀 系统特点总结

### 核心优势
1. **基于LangGraph的状态机设计** - 支持复杂的条件分支和重试逻辑
2. **多Provider容错机制** - 智能Provider切换，确保服务可用性
3. **配额感知的重试策略** - 4种可配置的重试策略，适应不同场景
4. **参考脚本引导生成** - 4种风格模板，确保输出质量一致性
5. **实时流式响应** - FastAPI StreamingResponse支持实时进度反馈
6. **多语言本地化** - 13种语言支持，智能翻译验证

### 技术亮点
- **时效性优先**: 自动过滤过期新闻，避免无效处理
- **内容质量控制**: 多轮润色机制，英文字数精确控制
- **错误恢复**: 优雅的错误处理，支持部分失败场景
- **监控友好**: 完整的统计信息和元数据跟踪

### 文件位置说明
- **核心工作流**: `core/workflow/digital_human_workflow.py:56` - EnhancedDigitalHumanWorkflow类
- **配额管理**: `core/workflow/quota_retry_manager.py:243` - QuotaAwareWorkflow基类
- **API路由**: `core/routers/digital_human_router.py:37` - 流式响应接口
- **LangGraph配置**: `langgraph.json:4` - LangGraph Studio集成配置
- **参考脚本**: `config/reference_scripts.json` - 4种播报风格模板

这个系统是一个企业级的新闻自动化处理解决方案，融合了现代AI工作流技术、多Provider容错设计和完善的内容质量控制机制。