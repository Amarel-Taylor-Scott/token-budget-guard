"""Token budget guard for LLM prompts."""

import json
import re
import sys
from typing import Dict, Tuple


def estimate_tokens(text: str, compression_ratio: float = 0.75) -> int:
    """
    Estimate token count using a simple heuristic.

    Splits text on whitespace and punctuation, then applies a compression
    ratio. The result is always a non-negative integer: an empty or
    whitespace-only prompt yields ``0``, and a negative compression ratio
    is clamped to ``0``.
    """
    # Split on whitespace and punctuation
    tokens = re.findall(r'\b\w+\b', text)
    raw_count = len(tokens)
    ratio = max(0.0, compression_ratio)
    return int(raw_count * ratio)


def load_model_config(config_path: str) -> Dict:
    """Load model configuration from JSON file."""
    with open(config_path, 'r') as f:
        return json.load(f)


def check_budget(prompt_path: str, config_path: str) -> Tuple[bool, Dict]:
    """
    Check if prompt is within budget.
    
    Returns:
        Tuple of (is_within_budget, result_dict)
    """
    # Load prompt
    with open(prompt_path, 'r') as f:
        prompt_text = f.read()
    
    # Load config
    config = load_model_config(config_path)
    
    # Extract config values
    max_tokens = config['max_tokens']
    if not isinstance(max_tokens, int) or max_tokens < 0:
        raise ValueError("max_tokens must be a non-negative integer")
    price_per_1k = config.get('price_per_1k', 0.0)
    if price_per_1k < 0:
        raise ValueError("price_per_1k must be non-negative")
    compression_ratio = config.get('compression_ratio', 0.75)
    if not isinstance(compression_ratio, (int, float)) or compression_ratio < 0:
        raise ValueError("compression_ratio must be a non-negative number")

    # Estimate tokens
    estimated_tokens = estimate_tokens(prompt_text, compression_ratio)

    # Calculate cost
    estimated_cost = (estimated_tokens / 1000) * price_per_1k

    # Check budget
    within_budget = estimated_tokens <= max_tokens
    
    result = {
        'estimated_tokens': estimated_tokens,
        'max_tokens': max_tokens,
        'within_budget': within_budget,
        'estimated_cost': estimated_cost,
        'price_per_1k': price_per_1k,
        'compression_ratio': compression_ratio
    }
    
    return within_budget, result


def main():
    """Main CLI entry point."""
    if len(sys.argv) != 3:
        print("Usage: python -m token_budget_guard <prompt_file> <config_file>")
        sys.exit(1)
    
    prompt_path = sys.argv[1]
    config_path = sys.argv[2]
    
    try:
        within_budget, result = check_budget(prompt_path, config_path)
        
        print(f"Estimated tokens: {result['estimated_tokens']}")
        print(f"Max tokens: {result['max_tokens']}")
        print(f"Within budget: {'Yes' if result['within_budget'] else 'No'}")
        if result['price_per_1k'] > 0:
            print(f"Estimated cost: ${result['estimated_cost']:.4f}")
        
        if not within_budget:
            print("Error: Prompt exceeds token budget!", file=sys.stderr)
            sys.exit(1)
            
    except FileNotFoundError as e:
        print(f"Error: File not found - {e}", file=sys.stderr)
        sys.exit(1)
    except json.JSONDecodeError as e:
        print(f"Error: Invalid JSON in config file - {e}", file=sys.stderr)
        sys.exit(1)
    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()