# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Common Development Commands

### Service Management
```bash
# Start FastAPI server (default port 9101)
python main.py

# Start with custom port
python main.py --port 8080

# Install dependencies
pip install -r requirements.txt
```

### Testing and Development
```bash
# Run specific test files
python tests/test_gmini.py
python tests/test_qw3.py
python tests/test_stream.py

# Run workflow directly (for testing)
python core/workflow/digital_human_workflow.py
```

### LangGraph Integration
```bash
# The project uses LangGraph Studio with configuration in langgraph.json
# Entry point: digital_human_workflow.py:app
# Python version: 3.12
```

## Architecture Overview

### Core Workflow System
The system is built around a **LangGraph-based workflow** (`EnhancedDigitalHumanWorkflow`) that processes RSS news through a 9-step pipeline:

1. **RSS获取** → 2. **新闻解析** → 3. **时效性检查** → 4. **内容摘要** → 5. **脚本生成** → 6. **语言翻译** → 7. **内容润色** → 8. **语言验证** → 9. **输出格式化**

### Multi-Provider LLM Support
The `QuotaAwareWorkflow` base class provides intelligent LLM provider switching and quota management:
- **Primary**: OpenAI GPT models (配置的gpt-5-mini等)
- **Fallback Options**: Google Generative AI (gemini-2.0-flash-exp), DeepSeek, 千问, OpenRouter
- **Retry Strategies**: 4 configurable retry profiles (default, conservative, aggressive, quota_exceeded)

### Reference Script System
The system uses a sophisticated reference script matching mechanism:
- Configuration in `config/reference_scripts.json` with 4 styles (default, formal, conversational, breaking)
- Intelligent content selection based on reference script analysis
- Word count control with flexibility for content quality
- Dynamic style adaptation while preserving reference patterns

### API Layer
FastAPI service with streaming response capability:
- **Main endpoint**: `POST /api/digital_human/run`
- **Streaming**: Uses `StreamingResponse` for real-time workflow progress
- **Validation**: Pydantic models with comprehensive field validation

## Key Technical Components

### Workflow State Management
`WorkflowState` (Pydantic BaseModel) tracks the entire pipeline state with conditional routing:
- Freshness check with early termination for stale news
- Language detection with retry loops for translation accuracy
- Polish retry mechanism with configurable word limits
- Error handling with graceful fallbacks

### News Source Management
175 categorized RSS sources in `config/rss.json`:
- 15 categories from International News to Science
- Automatic source validation and parsing with feedparser
- Time-based filtering (configurable via `NEWS_FRESHNESS_DAYS`)

### Content Processing Pipeline
- **RSS Parsing**: feedparser with custom content cleaning
- **AI-Driven Summarization**: LLM-based analysis for key topics and sentiment
- **Script Generation**: Reference-guided content creation with metadata tracking
- **Multi-language Support**: 13 languages with automatic translation and validation
- **Content Polishing**: Iterative refinement with word count management

### Environment Configuration
Key environment variables:
- `MAX_WORDS_LIMIT`: English word count limit (default: 250)
- `NEWS_FRESHNESS_DAYS`: News age filter in days (default: 10)
- `OPENAI_BASE_URL`, `OPENAI_API_KEY`, `OPENAI_MODEL`: OpenAI configuration
- Google Cloud credentials for Vertex AI

### Error Handling and Resilience
- Quota-aware retry with exponential backoff
- Provider fallback mechanisms
- Graceful degradation for stale news
- Comprehensive logging with operation tracking

## Development Notes

### When Modifying Workflows
- All workflow nodes must return `WorkflowState` objects
- Use conditional edges for error handling and retries
- Test state transitions thoroughly with `create_workflow_instance()`

### When Adding New LLM Providers
- Extend `QuotaRetryManager` quota detection patterns
- Add provider-specific error handling in `call_with_retry`
- Update environment variable documentation

### When Modifying Reference Scripts
- Ensure JSON structure consistency in `reference_scripts.json`
- Test content selection logic with different reference script lengths
- Validate style adaptation across all supported languages