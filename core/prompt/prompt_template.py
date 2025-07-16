from langchain.prompts import PromptTemplate
def get_broadcast_script_prompt(source_name, news_summary, key_topics, sentiment, news_data, now_iso, reference_script=None):
    """
    Return the English prompt for generating a digital human news broadcast script.
    """
    key_topics_str = ', '.join(key_topics) if key_topics else 'None'
    
    reference_section = ""
    if reference_script:
        reference_section = f"""
[Reference Script Style]
Please refer to the following reference script for style, tone, and structure guidance:
{reference_script}

Use this reference as a template for your broadcast script, maintaining similar style, pacing, and narrative structure while adapting the content to the current news data.
"""
    
    return f'''
Based on the following news data, generate a complete news broadcast script with the following requirements:

[Format Requirements]
- Output only one complete broadcast script (full_broadcast_text), including: opening, multiple news segments (each segment should be marked as "News Segment 1:", "News Segment 2:", etc.), and a closing.
- The opening should directly introduce the news content or theme, and should NOT include any self-introduction or identity statement (such as "Hello everyone, I am..." or "Welcome to...").
- Each news segment should be detailed, including background, events, impact, and relevant comments, suitable for a 3-5 minute broadcast.
- The language should be natural and fluent, suitable for digital human broadcasting, with a professional, friendly, and engaging style.
- The ending should include a summary and outlook.
- Do not output structured fields like main_content or key_highlights, only output a single complete broadcast script.
- Return JSON with the following fields: broadcast_title, full_broadcast_text, broadcast_duration, tone_style, target_audience, generated_at, metadata.
- **Ensure the metadata field is a JSON object, not a string.**

[News Data]
Source: {source_name}
News Summary: {news_summary}
Key Topics: {key_topics_str}
Sentiment: {sentiment}

Cleaned News List:
{news_data}
{reference_section}
[Output JSON Example]
{{
  "broadcast_title": "Today's Environmental Highlights",
  "full_broadcast_text": "Today's environmental highlights: News Segment 1: ... News Segment 2: ... ... Thank you for listening, see you next time!",
  "broadcast_duration": "4min 10s",
  "tone_style": "Professional, authoritative, friendly",
  "target_audience": "People from all walks of life concerned about environment and technology",
  "generated_at": "2024-07-20T20:00:00",
  "metadata": {{
    "source_name": "{source_name}",
    "news_count": {len(news_data)},
    "generation_time": "{now_iso}",
    "workflow_version": "1.0"
  }}
}}

Strictly follow the above format and requirements to generate the content.
'''

def get_news_summary_prompt(source_name, news_list):
    """
    Return the English prompt for news summary, key topics, and sentiment analysis.
    """
    return f'''
Please analyze the following news data and provide a summary analysis:

Source: {source_name}
Number of news: {len(news_list)}

News data:
{news_list}

Please provide:
1. News summary: Summarize the main content and trends
2. Key topics: Extract main topics and keywords
3. Sentiment analysis: Overall sentiment (positive/negative/neutral)

Return in JSON format:
{{
    "summary": "News summary",
    "key_topics": ["Topic1", "Topic2", "Topic3"],
    "sentiment": "Sentiment analysis result"
}}
'''