# Token Budget Guard

A lightweight CLI tool to check if your LLM prompts stay within token budgets and estimate costs.

## What it does

This tool helps you avoid expensive LLM API calls by estimating the token count of your prompt before sending it. It uses a simple heuristic tokenizer (splitting on whitespace and punctuation) and applies a configurable compression ratio to estimate actual token usage.

## Installation

No installation required! This tool uses only Python standard library modules.

## Usage

```bash
python3 -m token_budget_guard <prompt_file> <config_file>
```

### Example

```bash
# Create a prompt file
echo "This is a sample prompt that we want to check for token budget." > prompt.txt

# Create a model config
echo '{"max_tokens": 100, "price_per_1k": 0.02, "compression_ratio": 0.75}' > config.json

# Check the prompt
python3 -m token_budget_guard prompt.txt config.json
```

## Configuration

The config file is a JSON with these fields:

- `max_tokens` (required): Maximum allowed tokens
- `price_per_1k` (optional): Price per 1000 tokens (for cost estimation)
- `compression_ratio` (optional, default 0.75): Ratio to apply to word count for token estimation

## How token estimation works

1. Split text on whitespace and punctuation to get word-like tokens
2. Apply compression ratio to estimate actual tokenizer output
3. Compare with max_tokens limit
4. Calculate cost if price_per_1k is provided

## Testing

Run tests with either:

```bash
python3 -m pytest -q
# or
python3 -m unittest discover
```