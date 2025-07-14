#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Digital Human News Broadcast Script Generation Workflow based on LangGraph
Uses the real LangGraph framework to build the workflow
"""
import json
import os
import re
import time
from datetime import datetime
from typing import Dict, List, Optional, Any
import urllib.request
import ssl
import feedparser
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.messages import HumanMessage
from langgraph.graph import StateGraph, END
from pydantic import BaseModel, Field
from dateutil import parser as date_parser
from datetime import datetime, timedelta
from dotenv import load_dotenv
load_dotenv()  # Automatically load environment variables from .env
from prompt_template import get_broadcast_script_prompt, get_news_summary_prompt
from logger_config import get_logger
logger = get_logger("app")

# Disable SSL verification warnings
ssl._create_default_https_context = ssl._create_unverified_context

# Initialize Gemini model
llm = ChatGoogleGenerativeAI(model="gemini-2.5-flash", temperature=0.3)

def clean_json_string(json_str: str) -> str:
    """Clean JSON string, remove markdown code block markers"""
    if not json_str:
        return ""
    # Remove markdown code block markers
    json_str = re.sub(r'^```json\s*', '', json_str, flags=re.IGNORECASE | re.MULTILINE)
    json_str = re.sub(r'^```\s*', '', json_str, flags=re.IGNORECASE | re.MULTILINE)
    json_str = re.sub(r'```$', '', json_str, flags=re.MULTILINE)
    # Remove leading "json" marker
    json_str = re.sub(r'^json\s*', '', json_str, flags=re.IGNORECASE | re.MULTILINE)
    # Clean extra whitespace
    json_str = json_str.strip()
    return json_str

def parse_llm_json_response(response_content: str) -> Optional[Dict[str, Any]]:
    """Parse LLM returned JSON response"""
    try:
        cleaned_json = clean_json_string(str(response_content))
        result = json.loads(cleaned_json)
        return result
    except json.JSONDecodeError as e:
        logger.error(f"JSON parsing failed: {e}")
        logger.error(f"Original content: {response_content[:200]}...")
        return None
    except Exception as e:
        logger.error(f"Exception occurred: {e}")
        return None

def safe_json_parse(content: str, fallback: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    if fallback is None:
        fallback = {"summary": "", "key_topics": [], "sentiment": "neutral"}
    import re
    # Remove markdown code block markers
    content = re.sub(r'^```json\s*|^```\s*|```$', '', content, flags=re.IGNORECASE | re.MULTILINE)
    content = content.strip()
    try:
        return json.loads(content)
    except Exception:
        match = re.search(r'\{[\s\S]*\}', content)
        if match:
            try:
                return json.loads(match.group())
            except Exception:
                pass
    logger.warning(f"Failed to parse JSON, using fallback value. Original content snippet: {content[:300]}")
    return fallback

# Define workflow state
class WorkflowState(BaseModel):
    """Workflow state"""
    rss_url: str
    source_name: str
    raw_xml: Optional[str] = None
    news_list: Optional[List[Dict[str, str]]] = None
    news_summary: Optional[str] = None
    key_topics: Optional[List[str]] = None
    sentiment_analysis: Optional[str] = None
    broadcast_script: Optional[str] = None
    final_output: Optional[Dict[str, Any]] = None
    error: Optional[str] = None

# Define output data structure
class NewsBroadcastOutput(BaseModel):
    broadcast_title: str = Field(description="Broadcast title")
    full_broadcast_text: str = Field(description="Complete broadcast script, including opening, multiple detailed news segments, and closing remarks")
    broadcast_duration: str = Field(description="Estimated broadcast duration")
    tone_style: str = Field(description="Broadcast style and tone")
    target_audience: str = Field(description="Target audience")
    generated_at: str = Field(description="Generation time")

class DigitalHumanNewsWorkflow:
    """Digital Human News Broadcast Workflow"""
    def __init__(self):
        self.llm = llm
        self.http_timeout = 30
        self.max_retries = 3
    def fetch_rss_data(self, state: WorkflowState) -> WorkflowState:
        """Fetch RSS data node"""
        try:
            logger.info(f"Fetching RSS: {state.rss_url}")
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
                            logger.error(f"Request failed, status: {response.status}")
                except Exception as e:
                    if attempt < self.max_retries - 1:
                        time.sleep(2)
            state.error = "Failed to fetch RSS data"
            return state
        except Exception as e:
            state.error = f"Exception while fetching RSS: {e}"
            return state
    def parse_news_content(self, state: WorkflowState) -> WorkflowState:
        """Parse news content node"""
        try:
            if not state.raw_xml:
                state.error = "No RSS data"
                return state
            logger.info("Parsing news content.")
            feed = feedparser.parse(state.raw_xml)
            news_list = []
            for entry in feed.entries[:10]:  # Get top 10 news
                content_value = ""
                if entry.get("content"):
                    content_list = entry.get("content")
                    if content_list and len(content_list) > 0 and content_list[0] is not None:
                        content_value = content_list[0].get("value", "")
                cleaned_title = self.clean_text_content(str(entry.get("title", "")))
                cleaned_summary = self.clean_text_content(str(entry.get("summary", "")))
                cleaned_content = self.clean_text_content(str(content_value))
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
            return state
    def check_news_freshness(self, state: WorkflowState) -> WorkflowState:
        """Check if all news are expired (over 2 days)"""
        if not state.news_list:
            state.error = "No available news data"
            return state
        now = datetime.now()
        fresh_news = []
        for news in state.news_list:
            pub_str = news.get("published", "")
            try:
                pub_time = date_parser.parse(pub_str)
                if (now - pub_time) <= timedelta(days=2):
                    fresh_news.append(news)
            except Exception:
                # If parsing fails, do not filter
                fresh_news.append(news)
        if not fresh_news:
            state.error = "All news are older than 2 days, workflow terminated"
            return state
        state.news_list = fresh_news
        return state
    def clean_text_content(self, text: str) -> str:
        """Clean text content"""
        if not text:
            return ""
        text = re.sub(r'<[^>]+>', '', text)
        text = re.sub(r'\s+', ' ', text)
        text = re.sub(r'[^\u4e00-\u9fff\w\s.,!?;:()\[\]{}""\'\'\-–—…]', '', text)
        text = re.sub(r'[.,!?;:]{2,}', '.', text)
        text = re.sub(r'[()\[\]{}""'']{2,}', '', text)
        return text.strip()
    def analyze_news_summary(self, state: WorkflowState) -> WorkflowState:
        """Analyze news summary node"""
        try:
            if not state.news_list:
                state.error = "No news data"
                return state
            logger.info("Analyzing news summary.")
            analysis_prompt = get_news_summary_prompt(state.source_name, state.news_list)
            response = self.llm.invoke([HumanMessage(content=analysis_prompt)])
            result = safe_json_parse(str(response.content))
            state.news_summary = result.get("summary", "")
            state.key_topics = result.get("key_topics", [])
            state.sentiment_analysis = result.get("sentiment", "")
            return state
        except Exception as e:
            state.error = f"News summary analysis failed: {e}"
            logger.error(state.error)
            return state
    def generate_broadcast_script(self, state: WorkflowState) -> WorkflowState:
        """Generate complete broadcast script node"""
        if not state.news_list or not state.news_summary:
            state.error = "Missing news data or summary"
            return state
        logger.info("Generating broadcast script.")
        key_topics = state.key_topics or []
        sentiment = state.sentiment_analysis or "neutral"
        news_data = state.news_list[:5] if state.news_list else []
        now_iso = datetime.now().isoformat()
        script_prompt = get_broadcast_script_prompt(state.source_name, state.news_summary, key_topics, sentiment, json.dumps(news_data, ensure_ascii=False, indent=2), now_iso)
        try:
            response = self.llm.invoke([HumanMessage(content=script_prompt)])
            result = safe_json_parse(str(response.content))
            if not result:
                logger.error("LLM returned no content or format error.")
                state.error = "Failed to generate broadcast script"
                return state
            if isinstance(result.get("metadata"), str):
                try:
                    result["metadata"] = json.loads(result["metadata"])
                except Exception as e:
                    logger.error(f"Metadata string to dict failed: {e}")
                    state.error = f"Metadata field format error: {e}"
                    return state
            try:
                output = NewsBroadcastOutput(**result)
            except Exception as e:
                logger.error(f"Pydantic validation failed: {e}")
                state.error = f"Pydantic validation failed: {e}"
                return state
            state.final_output = output.dict()
            return state
        except Exception as e:
            logger.error(f"LLM call exception: {e}")
            state.error = f"Broadcast script generation exception: {e}"
            return state
    def format_final_output(self, state: WorkflowState) -> WorkflowState:
        """Format final output node"""
        try:
            if not state.final_output:
                state.error = "No broadcast script"
                return state
            output_with_metadata = {
                **state.final_output,
                "metadata": {
                    "source_name": state.source_name,
                    "rss_url": state.rss_url,
                    "news_count": len(state.news_list) if state.news_list else 0,
                    "generation_time": datetime.now().isoformat(),
                    "workflow_version": "1.0"
                }
            }
            state.final_output = output_with_metadata
            return state
        except Exception as e:
            state.error = f"Output formatting failed: {e}"
            return state
    def create_workflow(self) -> StateGraph:
        """Create workflow graph"""
        workflow = StateGraph(WorkflowState)
        workflow.add_node("fetch_rss", self.fetch_rss_data)
        workflow.add_node("parse_news", self.parse_news_content)
        workflow.add_node("check_freshness", self.check_news_freshness)
        workflow.add_node("analyze_summary", self.analyze_news_summary)
        workflow.add_node("generate_script", self.generate_broadcast_script)
        workflow.add_node("format_output", self.format_final_output)
        workflow.set_entry_point("fetch_rss")
        workflow.add_edge("fetch_rss", "parse_news")
        workflow.add_edge("parse_news", "check_freshness")
        workflow.add_edge("check_freshness", "analyze_summary")
        workflow.add_edge("analyze_summary", "generate_script")
        workflow.add_edge("generate_script", "format_output")
        workflow.add_edge("format_output", END)
        return workflow
    def run_workflow(self, rss_url: str, source_name: str) -> Dict[str, Any]:
        """Run workflow"""
        try:
            logger.info(f"Starting workflow for {source_name}")
            workflow = self.create_workflow()
            app = workflow.compile()
            initial_state = WorkflowState(
                rss_url=rss_url,
                source_name=source_name
            )
            result = app.invoke(initial_state)
            if result.get("error"):
                logger.error(f"Workflow failed: {result['error']}")
                return {"error": result["error"]}
            final_output = result.get("final_output", {})
            logger.info("Workflow completed.")
            return final_output
        except Exception as e:
            logger.error(f"Workflow exception: {e}")
            return {"error": str(e)}

def main():
    """Main function - Example usage"""
    workflow = DigitalHumanNewsWorkflow()
    test_sources = [
        #{
        #    "name": "Space Exploration",
        #    "url": "https://blogs.nasa.gov/spacex/feed/"
        #},
        {
            "name": "Environmental Science",
            "url": "https://insideclimatenews.org/feed/"
        }
    ]
    for source in test_sources:
        logger.info(f"Processing: {source['name']}")
        result = workflow.run_workflow(source['url'], source['name'])
        if "error" not in result:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"broadcast_script_{source['name']}_{timestamp}.json"
            with open(filename, 'w', encoding='utf-8') as f:
                json.dump(result, f, ensure_ascii=False, indent=2)
            logger.info(f"Saved to: {filename}")
        else:
            logger.error(f"Failed: {result['error']}")

if __name__ == "__main__":
    main() 