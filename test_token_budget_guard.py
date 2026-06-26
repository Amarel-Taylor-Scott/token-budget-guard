"""Tests for token budget guard."""

import json
import os
import tempfile
import unittest
from token_budget_guard.guard import estimate_tokens, check_budget


class TestTokenBudgetGuard(unittest.TestCase):
    
    def test_estimate_tokens_simple(self):
        """Test token estimation with simple text."""
        text = "Hello world this is a test"
        # 6 words * 0.75 compression = 4.5 -> 4 tokens
        self.assertEqual(estimate_tokens(text), 4)
    
    def test_estimate_tokens_with_punctuation(self):
        """Test token estimation with punctuation."""
        text = "Hello, world! This is a test."
        # 6 words * 0.75 compression = 4.5 -> 4 tokens
        self.assertEqual(estimate_tokens(text), 4)
    
    def test_estimate_tokens_custom_ratio(self):
        """Test token estimation with custom compression ratio."""
        text = "one two three"
        # 3 words * 1.0 compression = 3 tokens
        self.assertEqual(estimate_tokens(text, compression_ratio=1.0), 3)
        # 3 words * 0.5 compression = 1.5 -> 1 token
        self.assertEqual(estimate_tokens(text, compression_ratio=0.5), 1)
    
    def test_check_budget_within_limit(self):
        """Test checking budget when within limit."""
        with tempfile.TemporaryDirectory() as tmpdir:
            # Create prompt file
            prompt_path = os.path.join(tmpdir, "prompt.txt")
            with open(prompt_path, 'w') as f:
                f.write("This is a short prompt")
            
            # Create config file
            config_path = os.path.join(tmpdir, "config.json")
            config = {
                "max_tokens": 100,
                "price_per_1k": 0.02,
                "compression_ratio": 0.75
            }
            with open(config_path, 'w') as f:
                json.dump(config, f)
            
            # Check budget
            within_budget, result = check_budget(prompt_path, config_path)
            
            self.assertTrue(within_budget)
            self.assertTrue(result['within_budget'])
            self.assertEqual(result['max_tokens'], 100)
            self.assertGreater(result['estimated_tokens'], 0)
            self.assertLess(result['estimated_tokens'], 100)
            self.assertEqual(result['price_per_1k'], 0.02)
            self.assertEqual(result['compression_ratio'], 0.75)
    
    def test_check_budget_exceeds_limit(self):
        """Test checking budget when exceeding limit."""
        with tempfile.TemporaryDirectory() as tmpdir:
            # Create prompt file with long text
            prompt_path = os.path.join(tmpdir, "prompt.txt")
            with open(prompt_path, 'w') as f:
                # Create a long prompt that should exceed budget
                f.write("word " * 200)  # 200 words
            
            # Create config file with small limit
            config_path = os.path.join(tmpdir, "config.json")
            config = {
                "max_tokens": 10,  # Very small limit
                "price_per_1k": 0.02,
                "compression_ratio": 0.75
            }
            with open(config_path, 'w') as f:
                json.dump(config, f)
            
            # Check budget
            within_budget, result = check_budget(prompt_path, config_path)
            
            self.assertFalse(within_budget)
            self.assertFalse(result['within_budget'])
            self.assertEqual(result['max_tokens'], 10)
            self.assertGreater(result['estimated_tokens'], 10)
    
    def test_check_budget_cost_calculation(self):
        """Test cost calculation."""
        with tempfile.TemporaryDirectory() as tmpdir:
            # Create prompt file
            prompt_path = os.path.join(tmpdir, "prompt.txt")
            with open(prompt_path, 'w') as f:
                f.write("This is a test prompt with several words")

            # Create config file
            config_path = os.path.join(tmpdir, "config.json")
            config = {
                "max_tokens": 100,
                "price_per_1k": 0.03,  # $0.03 per 1k tokens
                "compression_ratio": 0.75
            }
            with open(config_path, 'w') as f:
                json.dump(config, f)

            # Check budget
            _, result = check_budget(prompt_path, config_path)

            # Verify cost calculation
            expected_tokens = result['estimated_tokens']
            expected_cost = (expected_tokens / 1000) * 0.03
            self.assertAlmostEqual(result['estimated_cost'], expected_cost, places=6)

    def test_estimate_tokens_empty_and_whitespace(self):
        """Empty or whitespace-only prompts should estimate 0 tokens."""
        self.assertEqual(estimate_tokens(""), 0)
        self.assertEqual(estimate_tokens("   "), 0)
        self.assertEqual(estimate_tokens("\n\t  \n"), 0)

    def test_estimate_tokens_negative_compression_clamped(self):
        """Negative compression ratios are clamped to 0."""
        self.assertEqual(estimate_tokens("one two three", compression_ratio=-0.5), 0)
        self.assertEqual(estimate_tokens("one two three", compression_ratio=0.0), 0)

    def test_check_budget_rejects_invalid_config(self):
        """Invalid config values must raise ValueError."""
        with tempfile.TemporaryDirectory() as tmpdir:
            prompt_path = os.path.join(tmpdir, "prompt.txt")
            with open(prompt_path, 'w') as f:
                f.write("hello world")

            config_path = os.path.join(tmpdir, "config.json")

            for bad_config in (
                {"max_tokens": -10},
                {"max_tokens": 10, "compression_ratio": -0.5},
                {"max_tokens": 10, "price_per_1k": -0.02},
                {"max_tokens": "lots"},
            ):
                with open(config_path, 'w') as f:
                    json.dump(bad_config, f)
                with self.assertRaises(ValueError):
                    check_budget(prompt_path, config_path)


if __name__ == '__main__':
    unittest.main()