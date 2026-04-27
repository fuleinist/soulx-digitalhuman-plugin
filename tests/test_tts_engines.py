"""Tests for TTS engines."""

import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from engines.registry import get_tts_engine


class TestRegistry(unittest.TestCase):
    def test_get_edge_engine(self):
        try:
            from engines.edge_tts_engine import EdgeTTSEngine
            engine = get_tts_engine("edge")
            self.assertIsInstance(engine, EdgeTTSEngine)
        except FileNotFoundError:
            self.skipTest("edge-tts not installed")

    def test_get_invalid_engine(self):
        with self.assertRaises(ValueError):
            get_tts_engine("nonexistent_engine")


if __name__ == "__main__":
    unittest.main()