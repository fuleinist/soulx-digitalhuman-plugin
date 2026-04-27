"""Tests for the SoulX FlashTalk avatar engine."""

import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from engines.flashtalk_engine import SoulXFlashTalkEngine


class TestFlashTalkEngine(unittest.TestCase):
    def test_init_defaults(self):
        engine = SoulXFlashTalkEngine()
        self.assertIsInstance(engine.gpu_ids, list)
        self.assertFalse(engine.cpu_offload)

    def test_init_with_args(self):
        engine = SoulXFlashTalkEngine(gpu_ids=[0, 1], cpu_offload=True)
        self.assertEqual(engine.gpu_ids, [0, 1])
        self.assertTrue(engine.cpu_offload)

    def test_is_available(self):
        engine = SoulXFlashTalkEngine()
        # Returns bool even if nvidia-smi missing
        result = engine.is_available()
        self.assertIsInstance(result, bool)


if __name__ == "__main__":
    unittest.main()