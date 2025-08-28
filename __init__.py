"""
ComfyUI Digital Human RSS News Broadcast System
数字人RSS新闻播报系统 - ComfyUI节点版本
"""

try:
    from .nodes.rss_feed_loader import RSSFeedLoader
    from .nodes.news_analyzer import NewsAnalyzer
    from .nodes.script_generator import BroadcastScriptGenerator
    from .nodes.translator import MultiLanguageTranslator
    from .nodes.content_polisher import ContentPolisher
    from .nodes.output_formatter import OutputFormatter
    from .nodes.llm_provider import LLMProvider
    from .nodes.reference_script_loader import ReferenceScriptLoader
    from .nodes.rss_source_selector import RSSSourceSelector
except ImportError:
    # Fallback for direct execution
    from nodes.rss_feed_loader import RSSFeedLoader
    from nodes.news_analyzer import NewsAnalyzer
    from nodes.script_generator import BroadcastScriptGenerator
    from nodes.translator import MultiLanguageTranslator
    from nodes.content_polisher import ContentPolisher
    from nodes.output_formatter import OutputFormatter
    from nodes.llm_provider import LLMProvider
    from nodes.reference_script_loader import ReferenceScriptLoader
    from nodes.rss_source_selector import RSSSourceSelector

NODE_CLASS_MAPPINGS = {
    "RSSFeedLoader": RSSFeedLoader,
    "NewsAnalyzer": NewsAnalyzer,
    "BroadcastScriptGenerator": BroadcastScriptGenerator,
    "MultiLanguageTranslator": MultiLanguageTranslator,
    "ContentPolisher": ContentPolisher,
    "OutputFormatter": OutputFormatter,
    "LLMProvider": LLMProvider,
    "ReferenceScriptLoader": ReferenceScriptLoader,
    "RSSSourceSelector": RSSSourceSelector,
}

NODE_DISPLAY_NAME_MAPPINGS = {
    "RSSFeedLoader": "RSS Feed Loader",
    "NewsAnalyzer": "News Analyzer", 
    "BroadcastScriptGenerator": "Broadcast Script Generator",
    "MultiLanguageTranslator": "Multi-Language Translator",
    "ContentPolisher": "Content Polisher",
    "OutputFormatter": "Output Formatter",
    "LLMProvider": "LLM Provider",
    "ReferenceScriptLoader": "Reference Script Loader",
    "RSSSourceSelector": "RSS Source Selector",
}

__all__ = ['NODE_CLASS_MAPPINGS', 'NODE_DISPLAY_NAME_MAPPINGS']