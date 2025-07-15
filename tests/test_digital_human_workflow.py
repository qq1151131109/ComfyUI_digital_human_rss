import unittest
from unittest.mock import patch, MagicMock
import sys
import os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '../')))
from core.digital_human_workflow import EnhancedDigitalHumanWorkflow
from core.digital_human_workflow import WorkflowState

class TestEnhancedDigitalHumanWorkflow(unittest.TestCase):
    def setUp(self):
        self.workflow = EnhancedDigitalHumanWorkflow()
        self.state = WorkflowState()
        self.state.rss_url = "https://www.theguardian.com/world/rss"
        self.state.source_name = "Example News"

    @patch("core.digital_human_workflow.urllib.request.urlopen")
    def test_fetch_rss_data(self, mock_urlopen):
        mock_response = MagicMock()
        mock_response.read.return_value = b"<rss>mock xml</rss>"
        mock_response.status = 200
        mock_urlopen.return_value.__enter__.return_value = mock_response
        state = self.workflow.fetch_rss_data(self.state)
        self.assertIsNotNone(state.raw_xml)
        if state.raw_xml is not None:
            self.assertIn("<rss>mock xml</rss>", state.raw_xml)
        self.assertIsNone(state.error)

    @patch("core.digital_human_workflow.clean_text_content", side_effect=lambda x: x)
    def test_parse_news_content(self, mock_clean):
        self.state.raw_xml = """
        <rss><channel><item><title>Test</title><link>url</link><published>2024-01-01</published><summary>Summary</summary></item></channel></rss>
        """
        with patch("core.digital_human_workflow.feedparser.parse") as mock_parse:
            mock_parse.return_value.entries = [
                {"title": "Test", "link": "url", "published": "2024-01-01", "summary": "Summary", "content": None}
            ]
            state = self.workflow.parse_news_content(self.state)
            self.assertIsNotNone(state.news_list)
            if state.news_list is not None:
                self.assertEqual(len(state.news_list), 1)
            self.assertIsNone(state.error)

    def test_check_news_freshness(self):
        from datetime import datetime, timedelta
        now = datetime.now()
        self.state.news_list = [
            {"published": (now.isoformat()), "title": "Fresh News"},
            {"published": (now - timedelta(days=3)).isoformat(), "title": "Old News"}
        ]
        state = self.workflow.check_news_freshness(self.state)
        self.assertIsNotNone(state.news_list)
        if state.news_list is not None:
            self.assertEqual(len(state.news_list), 1)
        self.assertIsNone(state.error)

    @patch.object(EnhancedDigitalHumanWorkflow, "safe_llm_call")
    def test_analyze_news_summary(self, mock_llm):
        self.state.news_list = [{"title": "Test"}]
        mock_llm.return_value = MagicMock(content='{"summary": "test summary", "key_topics": ["topic1"], "sentiment": "neutral"}')
        state = self.workflow.analyze_news_summary(self.state)
        self.assertEqual(state.news_summary, "test summary")
        self.assertIsNone(state.error)

    @patch.object(EnhancedDigitalHumanWorkflow, "safe_llm_call")
    def test_generate_broadcast_script(self, mock_llm):
        self.state.news_list = [{"title": "Test"}]
        self.state.news_summary = "summary"
        mock_llm.return_value = MagicMock(content='{"broadcast_title": "title", "full_broadcast_text": "text", "broadcast_duration": "5min", "tone_style": "neutral", "target_audience": "all", "generated_at": "now"}')
        state = self.workflow.generate_broadcast_script(self.state)
        self.assertIsNotNone(state.final_output)
        if state.final_output is not None:
            self.assertIn("broadcast_title", state.final_output)
        self.assertIsNone(state.error)

    @patch.object(EnhancedDigitalHumanWorkflow, "safe_llm_call")
    def test_translate_script(self, mock_llm):
        self.workflow.language = "Chinese"
        self.state.final_output = {"full_broadcast_text": "Hello"}
        mock_llm.return_value = MagicMock(content="你好")
        state = self.workflow.translate_script(self.state)
        self.assertIsNotNone(state.final_output)
        if state.final_output is not None:
            self.assertIn("full_broadcast_text", state.final_output)
            self.assertEqual(state.final_output["full_broadcast_text"], "你好")
        self.assertIsNone(state.error)

    @patch.object(EnhancedDigitalHumanWorkflow, "safe_llm_call")
    def test_detect_language(self, mock_llm):
        self.workflow.language = "Chinese"
        self.state.final_output = {"full_broadcast_text": "你好"}
        mock_llm.return_value = MagicMock(content="Yes")
        state = self.workflow.detect_language(self.state)
        self.assertIsNone(state.error)

    def test_format_final_output(self):
        self.state.final_output = {"broadcast_title": "title"}
        self.state.news_list = [{"title": "Test"}]
        state = self.workflow.format_final_output(self.state)
        self.assertIsNotNone(state.final_output)
        if state.final_output is not None:
            self.assertIn("metadata", state.final_output)
        self.assertIsNone(state.error)

    @patch.object(EnhancedDigitalHumanWorkflow, "fetch_rss_data")
    @patch.object(EnhancedDigitalHumanWorkflow, "parse_news_content")
    @patch.object(EnhancedDigitalHumanWorkflow, "check_news_freshness")
    @patch.object(EnhancedDigitalHumanWorkflow, "analyze_news_summary")
    @patch.object(EnhancedDigitalHumanWorkflow, "generate_broadcast_script")
    @patch.object(EnhancedDigitalHumanWorkflow, "translate_script")
    @patch.object(EnhancedDigitalHumanWorkflow, "detect_language")
    @patch.object(EnhancedDigitalHumanWorkflow, "format_final_output")
    def test_run_workflow(self, m_format, m_detect, m_translate, m_generate, m_analyze, m_check, m_parse, m_fetch):
        # Mock each step to just pass state through
        for m in [m_fetch, m_parse, m_check, m_analyze, m_generate, m_translate, m_detect, m_format]:
            m.side_effect = lambda s: s
        with patch("core.digital_human_workflow.StateGraph") as mock_graph:
            mock_app = MagicMock()
            mock_app.invoke.return_value = {"final_output": {"broadcast_title": "title"}}
            mock_graph.return_value.compile.return_value = mock_app
            result = self.workflow.run_workflow("url", "name")
            self.assertIsNotNone(result)
            if result is not None:
                self.assertIn("broadcast_title", result)

if __name__ == "__main__":
    unittest.main() 