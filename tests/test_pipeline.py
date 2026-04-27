"""Tests for the avatar pipeline."""

import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.avatar_pipeline import _truncate, SoulXAvatarPipeline


class TestTruncate(unittest.TestCase):
    def test_short_text_passthrough(self):
        text = "Hello world."
        self.assertEqual(_truncate(text, 500), text)

    def test_long_text_truncated(self):
        text = "A" * 1000
        result = _truncate(text, 100)
        self.assertLessEqual(len(result), 100)
        self.assertTrue(result.endswith("…"))

    def test_sentence_boundary(self):
        text = "First sentence. Second sentence. Third sentence."
        result = _truncate(text, 20)
        self.assertLessEqual(len(result), 30)
        # Should cut at a sentence boundary
        self.assertIn(result, text)


class TestAvatarPipeline(unittest.TestCase):
    def test_pipeline_init(self):
        pipeline = SoulXAvatarPipeline(skip_avatar=True)
        self.assertIsNotNone(pipeline.output_dir)

    def test_pipeline_truncate(self):
        # Skip avatar to avoid GPU dependencies
        pipeline = SoulXAvatarPipeline(skip_avatar=True)
        text = _truncate("Short text.", 500)
        self.assertIsInstance(text, str)


if __name__ == "__main__":
    unittest.main()