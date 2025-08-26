# 智能新闻API使用指南

## 概述

智能新闻API提供基于LLM的智能新闻创作服务，通过分析参考文案，自动从175个RSS源中解析、聚类、选择和创作相关新闻内容。

## 基础信息

- **服务地址**: `http://localhost:9101`
- **API版本**: `2.0`
- **文档地址**: `http://localhost:9101/docs`

## API接口

### 1. 智能新闻创作 - `/api/smart_news/create`

**功能**: 基于参考文案创作智能新闻内容

**方法**: `POST`

**请求示例**:
```bash
curl -X POST "http://localhost:9101/api/smart_news/create" \
  -H "Content-Type: application/json" \
  -d '{
    "reference_text": "今日国际新闻焦点集中在全球经济发展态势上。据最新统计数据显示，主要经济体GDP增长率呈现积极向好趋势，其中科技创新和绿色发展成为新的增长动力。专家分析认为，在数字化转型的推动下，各国经济复苏步伐正在加快，国际合作将进一步深化。",
    "target_language": "Chinese",
    "max_news_sources": 20,
    "quality_threshold": 0.7,
    "content_preferences": {
      "preferred_categories": ["International News", "Technology", "Business & Finance"],
      "content_style": "professional",
      "target_audience": "educated_professionals"
    }
  }'
```

**响应格式**: Server-Sent Events (SSE)
```json
data: {
  "task_id": "uuid-string",
  "status": "processing",
  "current_phase": "reference_analysis",
  "progress": 15,
  "message": "分析参考文案特征",
  "timestamp": "2024-01-01T12:00:00"
}

data: {
  "task_id": "uuid-string", 
  "status": "completed",
  "result": {
    "broadcast_title": "全球经济复苏态势积极向好",
    "full_broadcast_text": "...",
    "broadcast_duration": "3分钟",
    "tone_style": "专业权威",
    "target_audience": "专业人士",
    "metadata": {...}
  }
}
```

### 2. 参考文案分析 - `/api/smart_news/analyze`

**功能**: 深度分析参考文案特征

**方法**: `POST`

**请求示例**:
```bash
curl -X POST "http://localhost:9101/api/smart_news/analyze" \
  -H "Content-Type: application/json" \
  -d '{
    "reference_text": "今日国际新闻焦点集中在全球经济发展态势上...",
    "analysis_depth": "comprehensive"
  }'
```

**响应示例**:
```json
{
  "status": "success",
  "timestamp": "2024-01-01T12:00:00",
  "analysis_result": {
    "core_topics": ["全球经济", "科技创新", "国际合作"],
    "key_entities": ["GDP", "数字化转型", "经济体"],
    "content_depth": "moderate",
    "writing_style": "formal_analytical",
    "target_audience": "专业受众",
    "geographic_focus": ["global"],
    "narrative_angle": "客观分析",
    "key_keywords": ["经济发展", "增长率", "科技创新"]
  },
  "analysis_confidence": 0.89,
  "recommendations": [
    "内容深度适中，适合专业受众",
    "正式分析风格，适合权威新闻发布"
  ]
}
```

### 3. RSS源状态检查 - `/api/smart_news/sources/status`

**功能**: 检查RSS源健康状态

**方法**: `GET`

**请求示例**:
```bash
curl "http://localhost:9101/api/smart_news/sources/status"
```

**响应示例**:
```json
{
  "status": "success",
  "timestamp": "2024-01-01T12:00:00",
  "source_statistics": {
    "total_sources": 175,
    "categories": 15,
    "high_priority_sources": 45,
    "medium_priority_sources": 85,
    "low_priority_sources": 45
  },
  "health_check": {
    "test_sources_attempted": 5,
    "test_sources_successful": 4,
    "test_success_rate": 0.8,
    "test_news_found": 47,
    "average_response_time": 2.3
  }
}
```

### 4. 参考模板获取 - `/api/smart_news/templates`

**功能**: 获取可用的参考文案模板

**方法**: `GET`

**请求示例**:
```bash
curl "http://localhost:9101/api/smart_news/templates"
```

**响应示例**:
```json
{
  "status": "success",
  "timestamp": "2024-01-01T12:00:00",
  "available_templates": {
    "formal": {
      "name": "正式新闻风格",
      "description": "适合权威新闻发布的正式风格",
      "content_preview": "据最新消息...",
      "style_features": ["客观中性", "事实导向", "结构严谨"],
      "recommended_for": ["官方媒体", "新闻机构"]
    },
    "conversational": {
      "name": "对话式风格",
      "description": "轻松易懂的对话式新闻风格",
      "content_preview": "大家好，今天我们来聊聊...",
      "style_features": ["亲切自然", "通俗易懂", "互动性强"],
      "recommended_for": ["社交媒体", "大众平台"]
    }
  }
}
```

### 5. 服务健康检查 - `/api/smart_news/health`

**功能**: 检查服务健康状态

**方法**: `GET`

**请求示例**:
```bash
curl "http://localhost:9101/api/smart_news/health"
```

**响应示例**:
```json
{
  "status": "healthy",
  "timestamp": "2024-01-01T12:00:00",
  "service_name": "Smart News API",
  "version": "1.0.0",
  "components": {
    "llm_service": "healthy",
    "rss_parser": "healthy", 
    "workflow_engine": "healthy"
  }
}
```

## 工作流程说明

### 完整创作流程

1. **参考文案分析** (15%): 深度分析文案的主题、风格、受众特征
2. **RSS源解析** (25%): 并发解析175个RSS源，获取最新新闻
3. **内容预处理** (35%): 清理和标准化新闻内容
4. **智能聚类** (50%): LLM驱动的语义聚类分析
5. **集群评估** (60%): 评估聚类质量和相关性
6. **智能选题** (70%): 根据参考文案选择最佳话题
7. **内容创作** (85%): LLM生成高质量新闻内容
8. **后处理整合** (95%): 翻译、润色、语言验证
9. **格式化输出** (100%): 生成最终结构化输出

### 质量保证机制

- **多重验证**: 内容准确性、语言一致性、风格匹配
- **智能重试**: 自动重试失败的步骤，最多3次
- **质量阈值**: 可配置的内容质量标准
- **错误恢复**: 优雅的错误处理和降级策略

## 参数说明

### 请求参数

| 参数 | 类型 | 必填 | 说明 | 默认值 |
|------|------|------|------|--------|
| `reference_text` | string | 是 | 参考文案(100-10000字符) | - |
| `target_language` | string | 否 | 目标语言 | "Chinese" |
| `max_news_sources` | int | 否 | 最大RSS源数量(5-50) | 20 |
| `quality_threshold` | float | 否 | 质量阈值(0.3-1.0) | 0.7 |
| `content_preferences` | object | 否 | 内容偏好设置 | {} |

### 支持的语言

- Chinese (中文)
- English (英语) 
- Japanese (日语)
- German (德语)
- French (法语)
- Spanish (西班牙语)
- Korean (韩语)
- Arabic (阿拉伯语)
- Russian (俄语)
- Dutch (荷兰语)
- Italian (意大利语)
- Polish (波兰语)
- Portuguese (葡萄牙语)

## 错误处理

### 常见错误码

| 状态码 | 错误类型 | 说明 |
|--------|----------|------|
| 400 | 请求参数错误 | 参数验证失败 |
| 422 | 数据验证错误 | 请求数据格式错误 |
| 500 | 内部服务错误 | 工作流执行失败 |
| 503 | 服务不可用 | 依赖服务异常 |

### 错误响应格式

```json
{
  "task_id": "uuid-string",
  "status": "error",
  "error": "具体错误信息",
  "timestamp": "2024-01-01T12:00:00"
}
```

## 性能指标

### 预期响应时间

- **参考文案分析**: 10-30秒
- **完整创作流程**: 2-5分钟
- **RSS源状态检查**: 10-20秒
- **模板获取**: <1秒
- **健康检查**: <5秒

### 并发能力

- **同时处理任务**: 5个
- **RSS源解析并发**: 10个
- **LLM调用并发**: 3个

## 使用建议

1. **参考文案质量**: 提供100字以上的高质量参考文案，包含明确的主题和风格特征
2. **语言设置**: 确保target_language与期望输出语言一致
3. **质量阈值**: 建议设置为0.7-0.8获得最佳质量
4. **超时处理**: SSE连接建议设置5分钟超时
5. **错误重试**: 对于临时错误，建议间隔30秒后重试

## 集成示例

### JavaScript/Node.js

```javascript
const EventSource = require('eventsource');

const requestData = {
  reference_text: "你的参考文案...",
  target_language: "Chinese",
  quality_threshold: 0.8
};

const response = await fetch('http://localhost:9101/api/smart_news/create', {
  method: 'POST',
  headers: { 'Content-Type': 'application/json' },
  body: JSON.stringify(requestData)
});

const reader = response.body.getReader();
const decoder = new TextDecoder();

while (true) {
  const { done, value } = await reader.read();
  if (done) break;
  
  const chunk = decoder.decode(value);
  const lines = chunk.split('\n');
  
  for (const line of lines) {
    if (line.startsWith('data: ')) {
      const data = JSON.parse(line.slice(6));
      console.log('状态更新:', data);
      
      if (data.status === 'completed') {
        console.log('创作完成:', data.result);
        return;
      }
    }
  }
}
```

### Python

```python
import requests
import json
import sseclient

def create_smart_news(reference_text, target_language="Chinese"):
    url = "http://localhost:9101/api/smart_news/create"
    data = {
        "reference_text": reference_text,
        "target_language": target_language,
        "quality_threshold": 0.8
    }
    
    response = requests.post(url, json=data, stream=True)
    client = sseclient.SSEClient(response)
    
    for event in client.events():
        data = json.loads(event.data)
        print(f"状态: {data['status']}, 阶段: {data.get('current_phase', 'unknown')}")
        
        if data['status'] == 'completed':
            return data['result']
        elif data['status'] == 'error':
            raise Exception(data['error'])

# 使用示例
result = create_smart_news("你的参考文案内容...")
print("创作结果:", result)
```

## 支持与反馈

如有问题或建议，请查看API文档或提交issue。