from langchain.prompts import PromptTemplate
def get_broadcast_script_prompt(source_name, news_summary, key_topics, sentiment, news_data, now_iso, reference_script=None):
    """
    Return the English prompt for generating a digital human news broadcast script.
    """
    key_topics_str = ', '.join(key_topics) if key_topics else 'None'
    
    reference_section = ""
    if reference_script:
        reference_section = f"""
[Reference Script Template]
Please STRICTLY follow the structure, style, and format of the following reference script:

{reference_script}

CRITICAL REQUIREMENTS:
- First, analyze the reference script to determine how many news items/segments it contains
- Count the number of distinct news stories or topics covered in the reference script
- Analyze the reference script's word count and length distribution across segments
- Based on this analysis, select the SAME NUMBER of most valuable and relevant news items from the provided news data
- Selection criteria for valuable news: impact, relevance, timeliness, audience interest, and significance
- If reference script covers 1 news item → select 1 most valuable news from the data
- If reference script covers 2 news items → select 2 most valuable news from the data
- If reference script covers N news items → select N most valuable news from the data
- WORD COUNT CONTROL: Use the reference script's length as a guideline, but prioritize content quality and completeness
- If the reference script is approximately X words, aim for a similar range (±20%) while ensuring each news segment is fully developed
- Allow flexibility to exceed the reference length if needed to properly cover important details or context
- Allow flexibility to be shorter if the news content is more concise but complete
- Match the exact tone, pacing, and narrative style of the reference script
- Use similar sentence patterns, transitions, and rhetorical devices
- For EACH selected news item, create a corresponding segment that follows the reference script's pattern
- Maintain the same level of detail and depth in each segment as shown in the reference
- Follow the same format for introducing topics, presenting information, and concluding
- Adapt ONLY the content to the selected news data while preserving the reference script's unique characteristics
- If the reference script has specific phrases, expressions, or stylistic elements, incorporate them into your new script
"""
    
    return f'''
Based on the following news data, generate a complete news broadcast script with the following requirements:

[Format Requirements]
- Analyze the reference script to determine the exact number of news items it contains and its overall word count
- From all available news data, intelligently select the same number of most valuable and impactful news items
- Generate broadcast content with the selected news items, matching the reference script's structure and approximate length
- LENGTH CONTROL: Use reference script length as a baseline, but prioritize content completeness and quality over strict word limits
- Each selected news segment should follow the reference script's structure and style exactly, adapting only the specific news content
- Ensure each segment has sufficient detail to be informative and engaging, even if it means slight length variations
- The opening should directly introduce the news content or theme, and should NOT include any self-introduction or identity statement (such as "Hello everyone, I am..." or "Welcome to...").
- Each news segment should be appropriately detailed, including background, events, impact, and relevant comments, with natural flow and completeness.
- The language should be natural and fluent, suitable for digital human broadcasting, matching the reference script's tone and style.
- The ending should follow the reference script's closing pattern while summarizing the selected news content.
- Do not output structured fields like main_content or key_highlights, only output a single complete broadcast script.
- Return JSON with the following fields: broadcast_title, full_broadcast_text, broadcast_duration, tone_style, target_audience, generated_at, metadata.
- **Ensure the metadata field is a JSON object, not a string.**
- **CRITICAL: Balance reference script length guidance with content quality - never sacrifice completeness for arbitrary word limits.**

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
  "full_broadcast_text": "Today's environmental highlights: [Content with selected most valuable news items, structured according to reference script pattern and quantity] ... Thank you for listening, see you next time!",
  "broadcast_duration": "[Duration appropriate to content volume]",
  "tone_style": "[Matching reference script's tone and style]",
  "target_audience": "[Matching reference script's target audience]",
  "generated_at": "2024-07-20T20:00:00",
  "metadata": {{
    "source_name": "{source_name}",
    "news_count": "[Number of selected news items matching reference script]",
    "selected_news_count": "[Number of news items selected from available data]",
    "generation_time": "{now_iso}",
    "workflow_version": "1.0"
  }}
}}

Strictly follow the above format and requirements to generate the content. When a reference script is provided, prioritize replicating its exact structure and style over generic formatting guidelines. Use the reference script's length as guidance, but always ensure content quality and completeness take precedence over strict word count adherence.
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