#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import json
import re
import time
import os
from datetime import datetime
from typing import Dict, List, Optional, Any
import urllib.request
import feedparser
from langchain_core.messages import HumanMessage
from langgraph.graph import StateGraph, END
from pydantic import BaseModel, Field
from dateutil import parser as date_parser
from datetime import datetime, timedelta
from core.prompt.prompt_template import get_broadcast_script_prompt, get_news_summary_prompt
from core.logger.logger_config import get_logger
from core.workflow.quota_retry_manager import QuotaAwareWorkflow
from core.utils.utils import safe_json_parse, clean_text_content
import asyncio
from core.script.template_script import get_script_text


logger = get_logger("digital_human_workflow")

# Define workflow state
class WorkflowState(BaseModel):
    """Workflow state"""
    rss_url: str = "https://www.theguardian.com/world/rss"
    source_name: str = "The Guardian - World News"
    raw_xml: Optional[str] = None
    news_list: Optional[List[Dict[str, str]]] = None
    news_summary: Optional[str] = None
    key_topics: Optional[List[str]] = None
    sentiment_analysis: Optional[str] = None
    broadcast_script: Optional[str] = None
    reference_script: Optional[str] = ""
    reference_style: Optional[str] = "default"
    final_output: Optional[Dict[str, Any]] = None
    error: Optional[str] = None
    lang_check_attempts: Optional[int] = 0
    language: str = "English" # Added language parameter
    polish_attempts: Optional[int] = 0


# Define output data structure
class NewsBroadcastOutput(BaseModel):
    broadcast_title: str = Field(description="Broadcast title")
    full_broadcast_text: str = Field(description="Complete broadcast script, including opening, multiple detailed news segments, and closing remarks")
    broadcast_duration: str = Field(description="Estimated broadcast duration")
    tone_style: str = Field(description="Broadcast style and tone")
    target_audience: str = Field(description="Target audience")
    generated_at: str = Field(description="Generation time")


class EnhancedDigitalHumanWorkflow(QuotaAwareWorkflow):
    """Enhanced digital human news broadcast workflow"""
    
    def __init__(self, language: str = "English", retry_config: str = "default", reference_style: str = "default"):
        """
        Initialize enhanced workflow
        
        Args:
            language: Target language
            retry_config: Retry configuration name
            reference_style: Reference script style to use
        """
        super().__init__(language, retry_config)
        self.reference_style = reference_style
        self.default_reference_script = self._load_default_reference_script(reference_style)
        logger.info(f"Initialize enhanced workflow - Language: {language}, Retry config: {retry_config}, Reference style: {reference_style}")
    
    def _load_default_reference_script(self, style: str = "default") -> Optional[str]:
        """
        Load default reference script during initialization
        
        Args:
            style: Reference script style to load
            
        Returns:
            Reference script content or None if loading fails
        """
        try:
            # First try to load from config file
            config_file = "config/reference_scripts.json"
            if os.path.exists(config_file):
                with open(config_file, 'r', encoding='utf-8') as f:
                    reference_configs = json.load(f)
                
                # Get the selected style, default to "default"
                if style in reference_configs:
                    reference_script = reference_configs[style]["content"]
                    logger.info(f"Default reference script loaded successfully with style: {style}")
                    return reference_script
                else:
                    logger.warning(f"Reference style '{style}' not found, using default")
                    return reference_configs.get("default", {}).get("content", "")
            else:
                    return get_script_text()
        except Exception as e:
            logger.error(f"Failed to load default reference script: {e}")
            return None
    
    def fetch_rss_data(self, state: WorkflowState) -> WorkflowState:
        """Fetch RSS data"""
        try:
            logger.info(f"Fetching RSS data: {state.rss_url}")
            headers = {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
            }
            
            for attempt in range(self.max_retries):
                try:
                    request = urllib.request.Request(state.rss_url, headers=headers)
                    with urllib.request.urlopen(request, timeout=self.http_timeout) as response:
                        content = response.read().decode('utf-8')
                        if response.status == 200:
                            state.raw_xml = content
                            return state
                        else:
                            logger.error(f"Request failed, status code: {response.status}")
                except Exception as e:
                    if attempt < self.max_retries - 1:
                        time.sleep(2)
            
            state.error = "Failed to fetch RSS data"
            logger.error(f"Failed to fetch RSS data: {state.error}")
            return state
        except Exception as e:
            state.error = f"Exception occurred while fetching RSS data: {e}"
            logger.error(f"Failed to fetch RSS data: {state.error}")
            return state
    
    def parse_news_content(self, state: WorkflowState) -> WorkflowState:
        """Parse news content"""
        try:
            if not state.raw_xml:
                state.error = "No RSS data"
                logger.error(f"Failed to parse news: {state.error}")
                return state
            
            logger.info("Parsing news content")
            feed = feedparser.parse(state.raw_xml)
            news_list = []
            
            for entry in feed.entries[:self.top_news_count]:
                content_value = ""
                if entry.get("content"):
                    content_list = entry.get("content")
                    if content_list and len(content_list) > 0 and content_list[0] is not None:
                        content_value = content_list[0].get("value", "")
                
                cleaned_title = clean_text_content(str(entry.get("title", "")))
                cleaned_summary = clean_text_content(str(entry.get("summary", "")))
                cleaned_content = clean_text_content(str(content_value))
                
                news = {
                    "title": cleaned_title,
                    "link": entry.get("link", ""),
                    "published": entry.get("published", ""),
                    "summary": cleaned_summary,
                    "content": cleaned_content
                }
                news_list.append(news)
            
            state.news_list = news_list
            return state
        except Exception as e:
            state.error = f"Failed to parse news: {e}"
            logger.error(f"Failed to parse news: {state.error}")
            return state
    
    def check_news_freshness(self, state: WorkflowState) -> WorkflowState:
        """Check news freshness"""
        if not state.news_list:
            state.error = "No available news data"
            logger.error(f"News freshness check failed: {state.error}")
            return state
        
        now = datetime.now()
        fresh_news = []
        
        for news in state.news_list:
            pub_str = news.get("published", "")
            try:
                pub_time = date_parser.parse(pub_str)
                if (now - pub_time) <= timedelta(days=self.freshness_days):
                    fresh_news.append(news)
            except Exception:
                # If parsing fails, do not filter
                fresh_news.append(news)
        
        if not fresh_news:
            state.error = f"All news are older than {self.freshness_days} days, workflow terminated"
            logger.error(f"News freshness check failed: {state.error}")
            return state
        
        state.news_list = fresh_news
        return state
    
    def analyze_news_summary(self, state: WorkflowState) -> WorkflowState:
        """Analyze news summary"""
        try:
            if not state.news_list:
                state.error = "No news data"
                logger.error(f"News summary analysis failed: {state.error}")
                return state
            
            logger.info("Analyzing news summary")
            analysis_prompt = get_news_summary_prompt(state.source_name, state.news_list)
            
            # Use safe LLM call
            response = self.safe_llm_call(
                [HumanMessage(content=analysis_prompt)],
                "News summary analysis"
            )
            
            if response is None:
                state.error = "LLM call failed, all retries failed"
                logger.error(f"LLM call failed: {state.error}")
                return state
            
            result = safe_json_parse(str(response.content))
            state.news_summary = result.get("summary", "")
            state.key_topics = result.get("key_topics", [])
            state.sentiment_analysis = result.get("sentiment", "")
            
            return state
        except Exception as e:
            state.error = f"News summary analysis failed: {e}"
            logger.error(f"News summary analysis failed: {state.error}")
            return state
    

    def generate_broadcast_script(self, state: WorkflowState) -> WorkflowState:
        """Generate broadcast script with reference"""
        if not state.news_list or not state.news_summary:
            state.error = "Missing news data or summary"
            return state

        if state.reference_script == "":
            state.reference_script = self.default_reference_script

        logger.info("Generating broadcast script with reference")
        key_topics = state.key_topics or []
        sentiment = state.sentiment_analysis or "neutral"
        news_data = state.news_list[:self.top_news_count] if state.news_list else []
        now_iso = datetime.now().isoformat()
        
        script_prompt = get_broadcast_script_prompt(
            state.source_name, 
            state.news_summary, 
            key_topics, 
            sentiment, 
            json.dumps(news_data, ensure_ascii=False, indent=2), 
            now_iso,
            state.reference_script
        )
        
        try:
            # Use safe LLM call
            response = self.safe_llm_call(
                [HumanMessage(content=script_prompt)],
                "Broadcast script generation"
            )
            
            if response is None:
                state.error = "LLM call failed, all retries failed"
                logger.error(f"LLM call failed: {state.error}")
                return state
            
            result = safe_json_parse(str(response.content))
            if not result:
                state.error = "Failed to generate broadcast script"
                logger.error("LLM returned empty content or incorrect format")
                return state
            
            if isinstance(result.get("metadata"), str):
                try:
                    result["metadata"] = json.loads(result["metadata"])
                except Exception as e:
                    logger.error(f"Failed to convert metadata string to dict: {e}")
                    state.error = f"Metadata field format error: {e}"
                    return state
            
            try:
                output = NewsBroadcastOutput(**result)
            except Exception as e:
                logger.error(f"Pydantic validation failed: {e}")
                state.error = f"Pydantic validation failed: {e}"
                return state
            
            state.final_output = output.model_dump()
            return state
        except Exception as e:
            logger.error(f"LLM call exception: {e}")
            state.error = f"Broadcast script generation exception: {e}"
            return state
    
    def translate_script(self, state: WorkflowState) -> WorkflowState:
        """Translate script"""
        try:
            if not state.final_output:
                state.error = "No broadcast script to translate"
                logger.error(f"Translation failed: {state.error}")
                return state
            
            target_lang = state.language
            
            text_to_translate = state.final_output.get("full_broadcast_text", "")
            if not text_to_translate:
                state.error = "No text to translate"
                logger.error(f"translate_script: reference_script: {state.reference_script},target_lang: {target_lang},error: {state.error},text_to_translate: {text_to_translate}")
                return state

            # 简化：节点内最多 3 次重试（非空且不同于原文即接受），其余交由 detect_language 外层重试
            max_attempts = 3
            for _ in range(max_attempts):
                prompt = (
                    f"Please translate the following text into {target_lang}, keeping the original meaning and style.\n"
                    f"Output only the translated text, no explanations.\n\n[Text]\n{text_to_translate}"
                )
                response = self.safe_llm_call([HumanMessage(content=prompt)], "Script translation")
                if response is None:
                    continue
                translated = str(response.content).strip()
                if translated and translated != text_to_translate:
                    state.final_output["full_broadcast_text"] = translated
                    state.error = None
                    logger.info(f"translate_script: reference_script: {state.reference_script},target_lang: {target_lang},translated: {translated}")
                    return state

            logger.info(f"translate_script: reference_script: {state.reference_script},target_lang: {target_lang},translated: {translated}")
            # 未成功则不改动文本，交由 detect_language 再触发外层重试
            return state
        except Exception as e:
            state.error = f"Translation failed: {e}"
            logger.error(f"translate_script: reference_script: {state.reference_script},target_lang: {target_lang},translated: {translated}")
            logger.error(f"Translation failed: {state.error}")
            return state
    
    def polish_broadcast_text(self, state: WorkflowState) -> WorkflowState:
        """独立的润色节点：一次模型调用完成润色+长度控制；若英文仍超 260 词，设置重试标记，由外部工作流回跳本节点，最多 3 次；不强制截断，超过次数后直接放行。"""
        try:
            if not state.final_output:
                # 没有可润色内容，直接返回
                return state
            original_text = state.final_output.get("full_broadcast_text", "")
            if not isinstance(original_text, str) or not original_text.strip():
                return state
            
            lang = (state.language or "").strip().lower()
            has_limit = lang.startswith("english")
            max_words = self.max_words if has_limit else None

            # 单次模型调用：轻度润色 +（可选）限字
            combined = self._polish_and_enforce_length(
                original_text,
                language_hint=("English" if has_limit else (state.language or "")),
                max_words=max_words,
            )
            if isinstance(combined, str) and combined.strip():
                state.final_output["full_broadcast_text"] = combined.strip()
            else:
                state.final_output["full_broadcast_text"] = original_text

            # 外部循环控制：若英文仍超限，则设置错误标记并累计尝试次数
            if has_limit:
                wc = self._count_english_words(state.final_output.get("full_broadcast_text", ""))
                if wc > (max_words or 10**9):
                    if state.polish_attempts is None:
                        state.polish_attempts = 1
                    else:
                        state.polish_attempts += 1
                    if state.polish_attempts < 3:
                        state.error = "polish_over_limit"
                        logger.info(f"Polish over limit, attempt {state.polish_attempts}, words={wc}")
                        return state
                    else:
                        # 达到最大尝试次数：不强制截断，直接放行
                        state.error = None
                        state.polish_attempts = 0
                        logger.info(f"Polish max attempts reached, still over {max_words} words; proceeding without truncation")
                        return state

            # 无限制或已满足限制
            state.error = None
            state.polish_attempts = 0
            return state
        except Exception as e:
            logger.error(f"polish_broadcast_text node failed: {e}")
            # 不影响主流程
            return state

    def detect_language(self, state: WorkflowState) -> WorkflowState:
        """Detect language"""
        try:
            if not state.final_output:
                state.error = "No broadcast script to detect language"
                logger.error(f"Language detection failed: {state.error}")
                return state
            
            text = state.final_output.get("full_broadcast_text", "")
            if not text:
                state.error = "No text to detect language"
                logger.error(f"Language detection failed: {state.error}")
                return state
            
            target_lang = state.language
            prompt = f"Please determine whether the following text is in {target_lang}. Answer only 'Yes' or 'No':\n\n{text}"
            
            response = self.safe_llm_call(
                [HumanMessage(content=prompt)],
                "Language detection"
            )
            
            if response is None:
                state.error = "Language detection LLM call failed, all retries failed"
                logger.error(f"detect_language: reference_script: {state.reference_script},answer: {answer},target_lang: {target_lang}")
                logger.error(f"Language detection failed: {state.error}")
                return state
            
            answer = str(response.content).strip()
            
            # Record attempt count
            if state.lang_check_attempts is None:
                state.lang_check_attempts = 1
            else:
                state.lang_check_attempts += 1
            
            if answer == "Yes":
                state.error = None  # Clear error
                logger.info(f"detect_language: reference_script: {state.reference_script},answer: {answer},target_lang: {target_lang}")
                return state
            else:
                if state.lang_check_attempts >= 3:
                    state.error = f"Script language detection failed, tried 3 times and still not {target_lang}"
                    logger.error(f"detect_language: reference_script: {state.reference_script},answer: {answer},target_lang: {target_lang}")
                    logger.error(f"Language detection failed: {state.error}")
                    return state
                else:
                    state.error = "lang_not_match"  # Mark for retry
                    logger.error(f"detect_language: reference_script: {state.reference_script},answer: {answer},target_lang: {target_lang}")
                    logger.error(f"Language detection failed: {state.error}")
                    return state
        except Exception as e:
            state.error = f"Language detection failed: {e}"
            logger.error(f"detect_language: reference_script: {state.reference_script},answer: {answer},target_lang: {target_lang}")
            logger.error(f"Language detection failed: {state.error}")
            return state
    
    def format_final_output(self, state: WorkflowState) -> WorkflowState:
        """Format final output"""
        try:
            if not state.final_output:
                # Gracefully settle when news are stale
                stale_flag = f"older than {self.freshness_days} days"
                if state.error and isinstance(state.error, str) and stale_flag in state.error:
                    state.final_output = {
                        "broadcast_title": f"{state.source_name} - No fresh news",
                        "full_broadcast_text": "No fresh news",
                        "broadcast_duration": "0 min",
                        "tone_style": "neutral",
                        "target_audience": "General",
                        "generated_at": datetime.now().isoformat(),
                    }
                else:
                    state.error = "No broadcast script"
                    logger.error(f"Format final output failed: {state.error}")
                    logger.error(f"Format final output failed: {state.final_output}, \
                    reference_script: {state.reference_script}, \
                    metadata: {state.final_output.get('metadata',{})}")
                    return state
            
            output_with_metadata = {
                **state.final_output,
                "metadata": {
                    "source_name": state.source_name,
                    "rss_url": state.rss_url,
                    "news_count": len(state.news_list) if state.news_list else 0,
                    "generation_time": datetime.now().isoformat(),
                    "workflow_version": "2.0",
                    "retry_stats": self.get_retry_stats()
                }
            }
            
            state.final_output = output_with_metadata
            logger.info(f"Final output: {state.final_output}, \
            reference_script: {state.reference_script}, \
            metadata: {state.final_output.get('metadata',{})}")
            return state
        except Exception as e:
            state.error = f"Output formatting failed: {e}"
            logger.error(f"Format final output failed: {state.error}")
            logger.error(f"Format final output failed: {state.final_output}, \
            reference_script: {state.reference_script}, \
            metadata: {state.final_output.get('metadata',{})}")
            return state
    
    def create_workflow(self):
        """Create workflow graph"""
        logger.info("Creating enhanced workflow graph")
        
        workflow = StateGraph(WorkflowState)
        
        # Add nodes
        workflow.add_node("fetch_rss", self.fetch_rss_data)
        workflow.add_node("parse_news", self.parse_news_content)
        workflow.add_node("check_freshness", self.check_news_freshness)
        workflow.add_node("analyze_summary", self.analyze_news_summary)
        workflow.add_node("generate_script", self.generate_broadcast_script)
        workflow.add_node("translate_script", self.translate_script)
        workflow.add_node("polish_script", self.polish_broadcast_text)
        workflow.add_node("detect_language", self.detect_language)
        workflow.add_node("format_output", self.format_final_output)
        
        # Set entry point
        workflow.set_entry_point("fetch_rss")
        
        # Add edges
        workflow.add_edge("fetch_rss", "parse_news")
        workflow.add_edge("parse_news", "check_freshness")
        # Conditional edge after freshness check: if stale -> format_output to settle early
        def freshness_conditional(state):
            if state.error is None:
                return "ok"
            elif isinstance(state.error, str) and f"older than {self.freshness_days} days" in state.error:
                return "stale"
            else:
                return "fail"
        workflow.add_conditional_edges(
            "check_freshness",
            freshness_conditional,
            {
                "ok": "analyze_summary",
                "stale": "format_output",
                "fail": "format_output",
            },
        )
        workflow.add_edge("analyze_summary", "generate_script")
        workflow.add_edge("generate_script", "translate_script")
        workflow.add_edge("translate_script", "polish_script")
        # 在 polish_script 节点后根据是否超限决定回跳或继续
        def polish_conditional(state):
            if state.error is None:
                return "ok"
            elif state.error == "polish_over_limit":
                return "retry"
            else:
                return "fail"

        workflow.add_conditional_edges(
            "polish_script",
            polish_conditional,
            {
                "ok": "detect_language",
                "retry": "polish_script",
                "fail": "detect_language",
            },
        )
        
        # Conditional edge
        def lang_conditional(state):
            if state.error is None:
                return "ok"
            elif state.error == "lang_not_match":
                return "retry"
            else:
                return "fail"
        
        workflow.add_conditional_edges(
            "detect_language",
            lang_conditional,
            {
                "ok": "format_output",
                "retry": "translate_script",
                "fail": "format_output"
            }
        )
        
        workflow.add_edge("format_output", END)
        
        return workflow
    
    def create_workflow_instance(self):
        """Create workflow instance"""
        return self.create_workflow().compile()

    def _polish_and_enforce_length(self, text: str, language_hint: str = "English", max_words: Optional[int] = None) -> str:
        """一次调用同时完成轻度润色与可选的字数控制。若提供 max_words，则要求最终不超过该英文单词数。"""
        if not text:
            return text
        constraints = (
            "- If a word limit is provided, the final text MUST have at most the specified number of English words.\n"
            "- Prefer concise summarization while preserving key facts and structure if needed to meet the limit.\n"
            if isinstance(max_words, int) and max_words > 0 else
            ""
        )
        limit_header = f"[Word Limit]: {max_words}\n" if isinstance(max_words, int) and max_words > 0 else ""
        prompt = (
            "You are an expert copy editor for news broadcast scripts.\n"
            "Task: lightly polish the script and ensure clarity and fluency while preserving facts, numbers, names, and dates.\n"
            "Strict rules:\n"
            "- Do not change facts, numbers, names, or dates.\n"
            "- Preserve the original logical structure and segment order as much as possible.\n"
            "- Keep the original language and tone; do not add commentary.\n"
            "- Output only the final plain text; do not include explanations, metadata, or JSON.\n"
            + constraints +
            "\nEditing guidelines:\n"
            "- Normalize punctuation and spacing for the target language.\n"
            "- Fix run-on sentences and fragments.\n"
            "- Remove redundancy and repeated sentences.\n\n"
            f"[Language Hint]: {language_hint}\n"
            + limit_header +
            f"[Text]\n{text}"
        )
        response = self.safe_llm_call([HumanMessage(content=prompt)], "Combined polishing with optional length limit")
        if response is None:
            return text
        combined = str(response.content).strip()
        if not combined:
            return text
        return combined
    
    def _count_english_words(self, text: str) -> int:
        """粗略统计英文单词数。"""
        if not isinstance(text, str) or not text:
            return 0
        tokens = re.findall(r"[A-Za-z]+(?:'[A-Za-z]+)?", text)
        return len(tokens)

    def run_workflow(self, rss_url: str, source_name: str, reference_style: Optional[str] = None) -> Dict[str, Any]:
        """运行工作流，先初始化 state,再创建 workflow 实例化并执行"""
        try:
            logger.info(f"Start running enhanced workflow: {source_name}")
            initial_state = WorkflowState(
                rss_url=rss_url,
                source_name=source_name,
                reference_style=reference_style or self.reference_style
            )
            app = self.create_workflow_instance()
            result = app.invoke(initial_state)
            if result.get("error"):
                logger.error(f"Workflow failed: {result['error']}")
                return {"error": result["error"]}
            final_output = result.get("final_output", {})
            logger.info("Enhanced workflow completed")
            return final_output
        except Exception as e:
            logger.error(f"Workflow exception: {e}")
            return {"error": str(e)}


# Entry point for LangGraph Studio
def app():
    """LangGraph Studio entry point"""
    return EnhancedDigitalHumanWorkflow().create_workflow_instance()

graph = app() 

async def run_digital_human_workflow_async(
    rss_url: str,
    source_name: str,
    reference_script: str,
    language: str = "English", # Added language parameter
):
    """
    异步运行数字人新闻播报工作流，只返回最终结构化输出。

    Args:
        rss_url: RSS 源地址
        source_name: 新闻源名称
        reference_script: 参考文案

    Returns:
        dict: 最终结构化输出
    """
    if not rss_url or not source_name:
        raise ValueError("rss_url 和 source_name 不能为空")

    initial_state = WorkflowState(
        rss_url=rss_url,
        source_name=source_name,
        reference_script=reference_script,
        language=language,  # 默认为中文，可外部传入
    )

    try:
        async for s in graph.astream(input=initial_state, stream_mode="values"):
            yield json.dumps(s,ensure_ascii=False) + "\n"
    except Exception as e:
        print("graph.astream error:", e)
        yield f"data: error: {str(e)}\n\n"

if __name__ == "__main__":
    reference_script = get_script_text()
    
    async def main():
        """主函数，处理异步工作流输出"""
        print("开始运行数字人新闻播报工作流...")
        print("=" * 50)
        
        try:
            #async for output in run_digital_human_workflow_async("https://www.euronews.com/rss", "Euronews", reference_script):
            async for output in run_digital_human_workflow_async("https://www.crisisgroup.org/rss", "International Crisis Group", reference_script,language="English"):
                # 解析JSON输出
                try:
                    data = json.loads(output.strip())
                    if isinstance(data, dict):
                        if "final_output" in data:
                            final_output = data["final_output"]
                            if final_output:
                                print("✅ 工作流完成！")
                                print("📰 播报标题:", final_output.get("broadcast_title", "无标题"))
                                print("⏱️  播报时长:", final_output.get("broadcast_duration", "未知"))
                                print("🎭 播报风格:", final_output.get("tone_style", "未知"))
                                print("👥 目标受众:", final_output.get("target_audience", "未知"))
                                print("🕐 生成时间:", final_output.get("generated_at", "未知"))
                                print("\n📝 完整播报文案:")
                                print("-" * 30)
                                print(final_output.get("full_broadcast_text", "无内容"))
                                print("-" * 30)
                            else:
                                print("⚠️  工作流完成但无最终输出")
                        else:
                            # 显示其他状态信息
                            print(f"📊 处理状态: {data}")
                    else:
                        print(f"📄 输出: {data}")
                except json.JSONDecodeError:
                    # 如果不是JSON格式，直接打印
                    print(f"📄 输出: {output.strip()}")
                    
        except Exception as e:
            print(f"❌ 运行工作流时发生异常: {e}")
    
    # 运行异步主函数
    asyncio.run(main())