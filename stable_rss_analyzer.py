#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Stable RSS Analyzer
Includes retry mechanism and better error handling
"""
import json
import os
import re
import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime
from typing import Dict, List, Optional
import urllib.request
import urllib.error
import urllib.parse
import ssl
import feedparser
from langchain_google_genai import ChatGoogleGenerativeAI
from pydantic import BaseModel, Field

# Disable SSL verification warnings
ssl._create_default_https_context = ssl._create_unverified_context

# Set environment variables
os.environ["GOOGLE_API_KEY"] = "AIzaSyDQT_27VZPZwZROUuYa7SHr4xWjyigN8h0"
# Initialize Gemini model
llm = ChatGoogleGenerativeAI(model="gemini-2.5-flash", temperature=0.3)


# Define the Pydantic data model for RSS analysis results
class RSSAnalysisResult(BaseModel):
    """Structured data model for RSS analysis results"""
    
    # Basic information
    source_name: str = Field(description="Name of the RSS source")
    source_url: str = Field(description="URL of the RSS source")
    analysis_date: str = Field(description="Analysis date, format: YYYY-MM-DD HH:MM:SS")
    total_articles: int = Field(description="Total number of articles analyzed")
    
    # Data summary
    summary: str = Field(description="Overall analysis summary, a comprehensive overview of the RSS content")
    key_themes: List[str] = Field(description="List of main themes, key topics extracted from the news content")
    trending_topics: List[str] = Field(description="List of trending topics, currently most popular news topics")
    
    # Content analysis
    content_analysis: str = Field(description="Content analysis results, including sentiment analysis, key findings, etc.")
    
    # Original data
    original_news: List[Dict[str, str]] = Field(description="Complete RSS news data list, each item contains title, link, published, summary, content fields")


# Create LLM instance for structured output
structured_llm = llm.with_structured_output(RSSAnalysisResult)


class StableRSSAnalyzer:
    def __init__(self, rss_file: str = "rss.json", output_dir: str = "rss_analysis_output"):
        self.rss_file = rss_file
        self.output_dir = output_dir
        self.max_retries = 3
        self.retry_delay = 2  # Retry interval in seconds
        
        # Optimized timeout settings
        self.http_timeout = 30  # HTTP request timeout
        self.llm_timeout = 60   # LLM call timeout
        self.max_concurrent_requests = 5  # Default concurrency
        self.max_concurrent_llm = 3      # LLM concurrency limit
        
        # Thread lock for thread-safe operations
        self.lock = threading.Lock()
        
        # Load RSS data synchronously during initialization
        try:
            with open(self.rss_file, 'r', encoding='utf-8') as f:
                content = f.read()
                self.rss_data = json.loads(content)
        except Exception as e:
            print(f"❌ Failed to load RSS file: {e}")
            self.rss_data = {}
    
    def extract_json(self, text):
        """Remove markdown code block markers and 'json' prefix (allowing spaces or newlines after)"""
        text = text.strip()
        text = re.sub(r"^```json\s*|^```|^json\s*", "", text, flags=re.IGNORECASE | re.MULTILINE)
        text = re.sub(r"```$", "", text, flags=re.MULTILINE)
        return text.strip()

    def fetch_xml_text(self, url: str, timeout_seconds: Optional[int] = None, max_retries: int = 3) -> str:
        """Get XML text content using HTTP request with retry mechanism"""
        if timeout_seconds is None:
            timeout_seconds = self.http_timeout

        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
        }

        for attempt in range(max_retries):
            try:
                print(f"🔍 Attempt {attempt + 1}/{max_retries}: {url}")
                request = urllib.request.Request(url, headers=headers)
                with urllib.request.urlopen(request, timeout=timeout_seconds) as response:
                    content = response.read().decode('utf-8')
                    print(f"📊 Response status code: {response.status}")
                    
                    if response.status == 200:
                        print(f"✅ Successfully retrieved content, length: {len(content)} characters")
                        return content
                    else:
                        print(f"❌ Request failed, status code: {response.status}")
                        if attempt < max_retries - 1:
                            print(f"⏳ Retrying in 2 seconds...")
                            import time
                            time.sleep(2)
                        continue
                        
            except urllib.error.URLError as e:
                print(f"❌ URLError (attempt {attempt + 1}/{max_retries}): {e}, url:{url}")
                if attempt < max_retries - 1:
                    print(f"⏳ Retrying in 2 seconds...")
                    time.sleep(2)
                continue
            except Exception as e:
                print(f"❌ Request exception (attempt {attempt + 1}/{max_retries}): {e}, url:{url}")
                if attempt < max_retries - 1:
                    print(f"⏳ Retrying in 2 seconds...")
                    time.sleep(2)
                continue
        
        print(f"❌ All {max_retries} attempts failed: {url}")
        return ""

    def clean_text_content(self, text: str) -> str:
        """Clean text content, keep only plain text and ensure completeness"""
        if not text:
            return ""
        
        # Remove HTML tags
        import re
        text = re.sub(r'<[^>]+>', '', text)
        
        # Remove extra whitespace
        text = re.sub(r'\s+', ' ', text)
        
        # Remove special characters but keep Chinese, English, numbers, and basic punctuation
        text = re.sub(r'[^\u4e00-\u9fff\w\s.,!?;:()\[\]{}""\'\'\-–—…]', '', text)
        
        # Clean up redundant punctuation
        text = re.sub(r'[.,!?;:]{2,}', '.', text)
        text = re.sub(r'[()\[\]{}""'']{2,}', '', text)
        
        # Trim leading and trailing whitespace
        text = text.strip()
        
        return text
    
    def extract_news_from_rss(self, xml_text, num=10):
        """Extract news list from RSS XML with cleaned content"""
        feed = feedparser.parse(xml_text)
        news_list = []
        for entry in feed.entries[:num]:
            content_value = ""
            if entry.get("content"):
                content_list = entry.get("content")
                if content_list and len(content_list) > 0 and content_list[0] is not None:
                    content_value = content_list[0].get("value", "")
            
            # Clean text content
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
        return news_list
    
    def get_sources_by_title(self, title: str) -> List[Dict]:
        """Get all related RSS sources based on title"""
        sources = []
        for category, source_list in self.rss_data.items():
            if title in category:
                sources.extend(source_list)
        return sources
    
    def set_output_dir(self, output_dir: str):
        """Set output directory"""
        self.output_dir = output_dir
        print(f"📁 Output directory set to: {self.output_dir}")
    
    def ensure_output_dir(self, title: str, source_name: str):
        """Ensure output directory exists based on title and source_name"""
        # Clean special characters from title and source_name
        safe_title = "".join(c for c in title if c.isalnum() or c in (' ', '-', '_')).rstrip()
        safe_source_name = "".join(c for c in source_name if c.isalnum() or c in (' ', '-', '_')).rstrip()
        
        # Create directory structure: output_dir/title/source_name/
        title_dir = os.path.join(self.output_dir, safe_title)
        source_dir = os.path.join(title_dir, safe_source_name)
        
        if not os.path.exists(title_dir):
            os.makedirs(title_dir)
        if not os.path.exists(source_dir):
            os.makedirs(source_dir)
        
        return source_dir
    
    
    def save_analysis_result(self, title: str, source: Dict, analysis_result: str):
        """Save analysis result and XML metadata to local files"""
        source_dir = self.ensure_output_dir(title, source['name'])
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        
        # Save parsed data
        analysis_filename = f"analysis_{timestamp}.json"
        analysis_filepath = os.path.join(source_dir, analysis_filename)
        
        try:
            # Save analysis result
            with open(analysis_filepath, 'w', encoding='utf-8') as f:
                f.write(analysis_result)
            print(f"✅ Analysis result saved: {analysis_filepath}")
            
        except Exception as e:
            print(f"❌ Failed to save file {source_dir}: {e}")
    
    def analyze_single_source(self, title: str, source: Dict) -> Optional[str]:
        """Analyze single RSS source (with retry mechanism)"""
        try:
            print(f"🔍 Analyzing: {source['name']} ({source['link']})")
            
            result = self._parse_rss_with_llm_no_save(source['link'], num=10, source_name=source['name'])
            
            if result and result != "No XML content retrieved":
                self.save_analysis_result(title, source, result)
                return result
            else:
                error_msg = f"LLM analysis returned no valid content"
                print(f"⚠️ {error_msg}: {source['name']}")
                raise Exception(error_msg)
        except Exception as e:
            print(f"❌ Analysis failed {source['name']}: {e}")
            raise e  # Re-raise the exception to be caught by the caller
    
    def _parse_rss_with_llm_no_save(self, url: str, num: int = 3, source_name: str = "") -> str:
        """Parse RSS using structured output with timeout"""
        
        xml = self.fetch_xml_text(url)
        if not xml:
            return "No XML content retrieved"
        
        news_list = self.extract_news_from_rss(xml, num=num)
        
        # Build analysis prompt
        analysis_prompt = f"""
Please analyze the following RSS news data and provide a structured analysis result.

RSS Source Name: {source_name}
RSS Source URL: {url}

**Important**: The following news data has already been cleaned and processed. Please use this data directly for analysis.

Cleaned News Data: {json.dumps(news_list, ensure_ascii=False, indent=2)}

Please analyze the news content as follows:

1. **Data Summary**:
   - Provide an overall summary, summarizing the main content and trends
   - Extract main topics and keywords
   - Identify current trending topics

2. **Content Analysis**:
   - Sentiment analysis: overall sentiment tendency (positive/negative/neutral)
   - Key findings: important discoveries and breakthroughs extracted from the news
   - Research trends: identified research directions and trends
   - Technological progress: technological innovations and advances involved
   
   Please provide the content analysis as text, covering all aspects above.

3. **Original Data**:
   - The original_news field should contain the exact news_list data provided above
   - Each item in original_news should have: title, link, published, summary, content fields
   - IMPORTANT: Copy the complete news_list data exactly as provided into original_news field
   - Do not modify or process the data, just return it as is

Please ensure the returned structured data contains all required fields, and the original_news field must contain the complete RSS data as provided.
Analysis date: {datetime.now().strftime("%Y-%m-%d %H:%M:%S")}
"""
        
        try:
            # Direct LLM call without threading
            result = structured_llm.invoke(analysis_prompt)
            
            # Check if result is None
            if result is None:
                print(f"❌ LLM returned None for {source_name}")
                return ""
            
            # Use LLM-processed data instead of raw data
            result_dict = dict(result)
            
            # Ensure original_news field contains the cleaned data
            # If LLM didn't properly populate original_news, use our cleaned news_list
            original_news = result_dict.get('original_news')
            if not original_news or not isinstance(original_news, list) or all(not item for item in original_news):
                print(f"⚠️ LLM didn't properly populate original_news, using cleaned news_list")
                result_dict['original_news'] = news_list
            
            # Convert result to JSON string
            json_text = json.dumps(result_dict, indent=2, ensure_ascii=False)
            return json_text
            
        except Exception as e:
            print(f"❌ Structured analysis failed: {e}")
            return ""
    
    def analyze_by_title(self, title: str, max_concurrent: Optional[int] = None):
        """Analyze related RSS sources based on title with optimized concurrency using threads"""
        if max_concurrent is None:
            max_concurrent = self.max_concurrent_requests
            
        print(f"🎯 Starting analysis for title: {title}")
        print(f"⚙️ Using max_concurrent: {max_concurrent}")
        
        # Get related sources
        sources = self.get_sources_by_title(title)
        if not sources:
            print(f"❌ No categories found containing title '{title}'")
            return
        
        print(f"📊 Found {len(sources)} related RSS sources")
        
        # Execute analysis tasks using ThreadPoolExecutor
        successful = 0
        failed = 0
        failure_reasons = []
        
        with ThreadPoolExecutor(max_workers=max_concurrent) as executor:
            # Submit all tasks
            future_to_source = {
                executor.submit(self.analyze_single_source, title, source): source 
                for source in sources
            }
            
            # Collect results as they complete
            for future in as_completed(future_to_source):
                source = future_to_source[future]
                try:
                    result = future.result()
                    if result is not None:
                        successful += 1
                    else:
                        failed += 1
                        failure_reasons.append(f"  - {source['name']}: No content retrieved")
                except Exception as e:
                    failed += 1
                    failure_reasons.append(f"  - {source['name']}: {type(e).__name__}: {str(e)}")
        
        print(f"\n📈 Analysis completed:")
        print(f"✅ Successful: {successful}")
        print(f"❌ Failed: {failed}")
        if failure_reasons:
            print(f"📋 Failure reasons:")
            for reason in failure_reasons:
                print(reason)
        print(f"📁 Results saved in: {self.output_dir}/{title}")


def main():
    """Main function"""
    # Use stable analyzer
    analyzer = StableRSSAnalyzer()
    
    if not analyzer.rss_data:
        print("❌ Unable to load RSS data")
        return
    
    print(f"📁 Output directory: {analyzer.output_dir}")
    print("📋 Available categories:")
    for category in analyzer.rss_data.keys():
        print(f"  - {category}")
    
    # Analyze specific title with optimized concurrency
    print("Example: Analyzing RSS sources containing '健康与医疗'")
    analyzer.analyze_by_title("健康与医疗", max_concurrent=10)  # Lower concurrency
    
if __name__ == "__main__":
    main() 