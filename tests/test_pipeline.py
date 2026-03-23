"""Unit tests for the AI YouTube Trend Harvester pipeline."""

import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch


# ===========================================================================
# utils
# ===========================================================================

class TestUtils(unittest.TestCase):

    def test_sanitize_filename_basic(self):
        from ai_youtube_trends.utils import sanitize_filename
        self.assertEqual(sanitize_filename("MrBeast Controversy"), "mrbeast_controversy")

    def test_sanitize_filename_special_chars(self):
        from ai_youtube_trends.utils import sanitize_filename
        self.assertEqual(sanitize_filename("Bitcoin: $price!"), "bitcoin_price")

    def test_sanitize_filename_length_cap(self):
        from ai_youtube_trends.utils import sanitize_filename
        long_topic = "a" * 200
        self.assertLessEqual(len(sanitize_filename(long_topic)), 100)

    def test_merge_unique_no_duplicates(self):
        from ai_youtube_trends.utils import merge_unique
        result = merge_unique(["Alpha", "Beta"], ["Beta", "Gamma"])
        self.assertEqual(result, ["Alpha", "Beta", "Gamma"])

    def test_merge_unique_case_insensitive(self):
        from ai_youtube_trends.utils import merge_unique
        result = merge_unique(["Bitcoin"], ["BITCOIN", "Ethereum"])
        self.assertEqual(result, ["Bitcoin", "Ethereum"])

    def test_merge_unique_preserves_order(self):
        from ai_youtube_trends.utils import merge_unique
        result = merge_unique(["X", "Y"], ["Z", "A"])
        self.assertEqual(result, ["X", "Y", "Z", "A"])


# ===========================================================================
# trend_filter
# ===========================================================================

class TestTrendFilter(unittest.TestCase):

    def test_filters_out_pure_numbers(self):
        from ai_youtube_trends.trend_filter import filter_topics
        result = filter_topics(["12345", "Bitcoin crash"])
        topics = [r["topic"] for r in result]
        self.assertNotIn("12345", topics)
        self.assertIn("Bitcoin crash", topics)

    def test_filters_out_too_short(self):
        from ai_youtube_trends.trend_filter import filter_topics
        result = filter_topics(["hi", "MrBeast controversy"])
        topics = [r["topic"] for r in result]
        self.assertNotIn("hi", topics)

    def test_filters_out_adult_content(self):
        from ai_youtube_trends.trend_filter import filter_topics
        result = filter_topics(["xxx website", "Taylor Swift new song"])
        topics = [r["topic"] for r in result]
        self.assertNotIn("xxx website", topics)
        self.assertIn("Taylor Swift new song", topics)

    def test_sorted_descending_by_score(self):
        from ai_youtube_trends.trend_filter import filter_topics
        topics = [
            "a" * 10,  # short, low score
            "MrBeast controversy explained tutorial how-to guide",  # many evergreen words
        ]
        result = filter_topics(topics)
        if len(result) >= 2:
            self.assertGreaterEqual(result[0]["score"], result[1]["score"])

    def test_result_schema(self):
        from ai_youtube_trends.trend_filter import filter_topics
        result = filter_topics(["Bitcoin price crash"])
        self.assertTrue(len(result) > 0)
        item = result[0]
        self.assertIn("topic", item)
        self.assertIn("score", item)
        self.assertIn("category", item)
        self.assertIsInstance(item["score"], float)

    def test_empty_input(self):
        from ai_youtube_trends.trend_filter import filter_topics
        self.assertEqual(filter_topics([]), [])

    def test_deduplication(self):
        from ai_youtube_trends.trend_filter import filter_topics
        result = filter_topics(["Bitcoin crash", "Bitcoin crash", "Bitcoin crash"])
        self.assertEqual(len(result), 1)

    def test_category_detection(self):
        from ai_youtube_trends.trend_filter import filter_topics
        result = filter_topics(["OpenAI announces new AI model"])
        self.assertTrue(len(result) > 0)
        self.assertEqual(result[0]["category"], "tech")


# ===========================================================================
# storage
# ===========================================================================

class TestStorage(unittest.TestCase):

    def setUp(self):
        self.tmp = tempfile.mkdtemp()

    def _patch_paths(self):
        import ai_youtube_trends.storage as sm
        return (
            patch.object(sm, "_TRENDS_FILE", Path(self.tmp) / "trending_topics.json"),
            patch.object(sm, "_SCRIPTS_DIR", Path(self.tmp) / "video_scripts"),
            patch.object(sm, "_METADATA_DIR", Path(self.tmp) / "metadata"),
        )

    def test_save_and_load_trends(self):
        p1, p2, p3 = self._patch_paths()
        with p1, p2, p3:
            from ai_youtube_trends.storage import load_trends, save_trends
            save_trends(["Alpha", "Beta"])
            loaded = load_trends()
            self.assertIn("Alpha", loaded)
            self.assertIn("Beta", loaded)

    def test_save_trends_deduplicates(self):
        p1, p2, p3 = self._patch_paths()
        with p1, p2, p3:
            from ai_youtube_trends.storage import load_trends, save_trends
            save_trends(["Alpha", "Beta"])
            save_trends(["Beta", "Gamma"])
            loaded = load_trends()
            self.assertEqual(loaded.count("Beta"), 1)
            self.assertIn("Gamma", loaded)

    def test_load_trends_missing_file(self):
        p1, p2, p3 = self._patch_paths()
        with p1, p2, p3:
            from ai_youtube_trends.storage import load_trends
            result = load_trends()
            self.assertEqual(result, [])

    def test_save_script(self):
        p1, p2, p3 = self._patch_paths()
        with p1, p2, p3:
            from ai_youtube_trends.storage import save_script
            path = save_script("Bitcoin crash", "This is the script text.")
            self.assertTrue(path.exists())
            self.assertIn("bitcoin_crash", path.name)
            self.assertEqual(path.read_text(), "This is the script text.")

    def test_save_metadata(self):
        p1, p2, p3 = self._patch_paths()
        with p1, p2, p3:
            from ai_youtube_trends.storage import save_metadata
            meta = {"title": "Test", "description": "Desc", "tags": ["a"], "thumbnail_idea": "img"}
            path = save_metadata("Bitcoin crash", meta)
            self.assertTrue(path.exists())
            loaded = json.loads(path.read_text())
            self.assertEqual(loaded["title"], "Test")


# ===========================================================================
# script_generator
# ===========================================================================

class TestScriptGenerator(unittest.TestCase):

    def test_placeholder_returned_on_api_failure(self):
        from ai_youtube_trends.script_generator import generate_script
        with patch("ai_youtube_trends.script_generator._call_openai", side_effect=Exception("no key")):
            result = generate_script("Bitcoin crash")
        self.assertIn("PLACEHOLDER", result)
        self.assertIn("Bitcoin crash", result)

    def test_calls_openai_and_returns_text(self):
        from ai_youtube_trends.script_generator import generate_script
        with patch("ai_youtube_trends.script_generator._call_openai", return_value="Great script!"):
            result = generate_script("Bitcoin crash")
        self.assertEqual(result, "Great script!")

    def test_prompt_contains_topic(self):
        from ai_youtube_trends.script_generator import _PROMPT_TEMPLATE
        prompt = _PROMPT_TEMPLATE.format(topic="OpenAI news", length=1000)
        self.assertIn("OpenAI news", prompt)
        self.assertIn("Hook", prompt)
        self.assertIn("Call to action", prompt)


# ===========================================================================
# metadata_generator
# ===========================================================================

class TestMetadataGenerator(unittest.TestCase):

    def test_placeholder_returned_on_api_failure(self):
        from ai_youtube_trends.metadata_generator import generate_metadata
        with patch("ai_youtube_trends.metadata_generator._call_openai", side_effect=Exception("no key")):
            result = generate_metadata("MrBeast controversy")
        self.assertIn("title", result)
        self.assertIn("description", result)
        self.assertIn("tags", result)
        self.assertIn("thumbnail_idea", result)

    def test_parse_metadata_valid_response(self):
        from ai_youtube_trends.metadata_generator import _parse_metadata
        raw = (
            "Title: MrBeast Drama Explained\n"
            "Description: A deep dive into the controversy.\n"
            "Tags: mrbeast, drama, youtube\n"
            "Thumbnail Idea: Shocked face with big text.\n"
        )
        result = _parse_metadata(raw, "MrBeast controversy")
        self.assertEqual(result["title"], "MrBeast Drama Explained")
        self.assertIn("mrbeast", result["tags"])
        self.assertEqual(result["thumbnail_idea"], "Shocked face with big text.")

    def test_result_has_topic_key(self):
        from ai_youtube_trends.metadata_generator import generate_metadata
        with patch("ai_youtube_trends.metadata_generator._call_openai", return_value=(
            "Title: Test Title\nDescription: Desc.\nTags: tag1, tag2\nThumbnail Idea: img\n"
        )):
            result = generate_metadata("some topic")
        self.assertEqual(result["topic"], "some topic")


# ===========================================================================
# trends_fetcher – only tests the fallback parser (no network calls)
# ===========================================================================

class TestTrendsFetcher(unittest.TestCase):

    def test_fetch_returns_list(self):
        from ai_youtube_trends.trends_fetcher import fetch_trending_topics
        with patch("ai_youtube_trends.trends_fetcher._fetch_via_pytrends", side_effect=Exception("no pytrends")):
            with patch("ai_youtube_trends.trends_fetcher._fetch_via_http", return_value=["Topic A", "Topic B"]):
                result = fetch_trending_topics(region="united_states")
        self.assertIsInstance(result, list)
        self.assertIn("Topic A", result)

    def test_fetch_returns_empty_on_all_failures(self):
        from ai_youtube_trends.trends_fetcher import fetch_trending_topics
        with patch("ai_youtube_trends.trends_fetcher._fetch_via_pytrends", side_effect=Exception):
            with patch("ai_youtube_trends.trends_fetcher._fetch_via_http", side_effect=Exception):
                result = fetch_trending_topics()
        self.assertEqual(result, [])

    def test_http_fallback_parses_rss(self):
        from ai_youtube_trends.trends_fetcher import _fetch_via_http
        fake_rss = (
            "<rss><title><![CDATA[Google Trends]]></title>"
            "<title><![CDATA[Bitcoin price]]></title>"
            "<title><![CDATA[OpenAI news]]></title>"
            "</rss>"
        )
        mock_resp = MagicMock()
        mock_resp.text = fake_rss
        mock_resp.raise_for_status = MagicMock()
        with patch("requests.get", return_value=mock_resp):
            result = _fetch_via_http("US")
        self.assertIn("Bitcoin price", result)
        self.assertIn("OpenAI news", result)


# ===========================================================================
# main – integration (mocked)
# ===========================================================================

class TestMainPipeline(unittest.TestCase):

    def setUp(self):
        self.tmp = tempfile.mkdtemp()

    def test_pipeline_runs_end_to_end(self):
        import ai_youtube_trends.storage as sm
        import ai_youtube_trends.main as main_mod

        with (
            patch.object(sm, "_TRENDS_FILE", Path(self.tmp) / "trending_topics.json"),
            patch.object(sm, "_SCRIPTS_DIR", Path(self.tmp) / "video_scripts"),
            patch.object(sm, "_METADATA_DIR", Path(self.tmp) / "metadata"),
            patch("ai_youtube_trends.main.fetch_trending_topics",
                  return_value=["MrBeast controversy", "Bitcoin price crash", "OpenAI new model"]),
            patch("ai_youtube_trends.main.generate_script", return_value="Script text"),
            patch("ai_youtube_trends.main.generate_metadata",
                  return_value={"topic": "x", "title": "T", "description": "D",
                                "tags": [], "thumbnail_idea": "I"}),
        ):
            main_mod.run_pipeline(region="united_states", videos_per_run=2)

        # Check that scripts and metadata were written
        scripts = list((Path(self.tmp) / "video_scripts").glob("*.txt"))
        metadata = list((Path(self.tmp) / "metadata").glob("*.json"))
        self.assertEqual(len(scripts), 2)
        self.assertEqual(len(metadata), 2)


if __name__ == "__main__":
    unittest.main()
