# RAG-K8S Model Benchmarks

Benchmark suite for comparing MLX model performance in the rag-k8s command planning task.

## Overview

The benchmarks test the MLX planner's ability to:
- Generate valid JSON output
- Produce syntactically correct kubectl commands
- Meet latency requirements
- Handle diverse K8s operations (restart, diagnose, logs, scale, etc.)

**What's tested**: The MLX planner component (`agent/plan.py`) which is shared across:
- Python API (`k8s_exec`)
- Server mode
- Chat interface (both command generation and Q&A)

## Quick Start

### 1. Install Dependencies

```bash
cd benchmark
pip install -r ../requirements.txt  # Or pip install -e ..
```

### 2. Run Benchmark

Compare all configured models:
```bash
python bench_models.py
```

Run a quick test (10 samples per model):
```bash
python bench_models.py --limit 10
```

With debug logging:
```bash
python bench_models.py --debug-log debug.log
```

### 3. View Results

Results are written to:
- `results.csv` - Per-sample detailed results
- `summary.md` - Aggregated metrics per model

## Configuration

### Models to Test

Edit `models.yaml`:

```yaml
models:
  # 3B models (fastest)
  - mlx-community/Llama-3.2-3B-Instruct-4bit
  - mlx-community/Ministral-3-3B-Instruct-2512-4bit

  # 7B models (balanced)
  - mlx-community/Mistral-7B-Instruct-v0.3-4bit
  - mlx-community/Qwen2.5-7B-Instruct-4bit

  # 13B+ models (highest quality)
  - mlx-community/OLMo-2-1124-13B-Instruct-4bit
  - mlx-community/CodeLlama-13b-Instruct-hf-4bit-MLX

  # Local converted models
  - ./models/Mistral-7B-Instruct-v0.3-4bit-mlx
```

**Tips:**
- Comment out models with `#` to skip them
- Use local paths for pre-converted models
- Models are loaded fresh for each benchmark (no caching)

### Test Cases

The prompts are generated from real K8s deployments and statefulsets:
- `prompts.json` - 226 test cases covering:
  - Different intents: restart, diagnose, logs, scale, status
  - Multiple namespaces: actions-runner-system, cert-manager, flux-system, etc.
  - Various resource types: deployments, statefulsets, pods

Regenerate prompts:
```bash
python build_prompts.py
```

This reads from:
- `deployments.tsv` - List of real deployments
- `statefulsets.tsv` - List of real statefulsets

## Metrics

### JSON Validity Rate

Percentage of outputs that are valid JSON with required fields:
- `intent`
- `namespace`
- `target`
- `command`

**Good**: >95%
**Acceptable**: >90%
**Poor**: <90%

### Command Regex Correctness

Percentage of commands matching expected kubectl syntax patterns:
- Restart: `kubectl rollout restart deployment/name -n namespace`
- Status: `kubectl rollout status deployment/name -n namespace`
- Scale: `kubectl scale deployment/name -n namespace --replicas=N`
- Logs: `kubectl logs pod-name -n namespace --since=15m --tail=300`

**Good**: >95%
**Acceptable**: >85%
**Poor**: <85%

### Latency (p50 / p95)

Time to generate each response in milliseconds.

**Target latencies** (M2 Max, 32GB RAM):
- 3B models: 1.5-2.5s
- 7B models: 2-4s
- 13B models: 3-6s

p95 should be <2x p50 (consistent performance).

### Output Tokens

Average number of tokens generated.

**Ideal**: 50-150 tokens (concise JSON)
**Acceptable**: 150-250 tokens
**Verbose**: >250 tokens (may indicate rambling)

## Recent Results

From January 16, 2026 benchmark (226 samples each):

| Model | Size | JSON Valid | CMD Regex | p50 Latency | Avg Tokens |
|-------|------|------------|-----------|-------------|------------|
| OLMo-2-1124-13B | 13B-4bit | 98.67% | **96.90%** | **1721ms** | 42 |
| Mistral-7B-v0.3 | 7B-4bit | **99.56%** | **97.79%** | 2049ms | 107 |
| Llama-3.2-3B | 3B-4bit | **99.56%** | 84.51% | 2108ms | 257 |
| Ministral-3-3B | 3B-4bit | 95.13% | 87.17% | 2431ms | 221 |
| Ministral-3-14B | 14B-4bit | 96.90% | 90.71% | 4744ms | 141 |

**Winner: Mistral-7B-Instruct-v0.3-4bit**
- Best command correctness (97.79%)
- Nearly perfect JSON validity (99.56%)
- Fast latency (2s median)
- Concise output (107 tokens)

**Runner-up: OLMo-2-1124-13B-Instruct-4bit**
- Excellent accuracy (96.90%)
- **Fastest latency** (1.7s median)
- Very concise (42 tokens - most efficient!)

## Adding New Models

### 1. From HuggingFace

```yaml
models:
  - mlx-community/YOUR-MODEL-NAME-4bit
```

The model will be downloaded automatically on first run.

### 2. Convert Local Model

If the model isn't available in MLX format:

```bash
# Install MLX conversion tools
pip install mlx-lm

# Convert from HuggingFace
python -m mlx_lm.convert \
  --hf-path mistralai/Mistral-7B-Instruct-v0.3 \
  --mlx-path ./models/Mistral-7B-Instruct-v0.3-4bit-mlx \
  --quantize \
  --q-bits 4

# Add to models.yaml
# - ./models/Mistral-7B-Instruct-v0.3-4bit-mlx
```

Conversion script for 13B models: `convert_13b.sh`

### 3. Test Single Model

```bash
# Edit models.yaml to include only your model
python bench_models.py --limit 10
```

## Interpreting Results

### Good Model Characteristics

1. **High JSON validity** (>95%): Model follows instruction format
2. **High command correctness** (>90%): Generates valid kubectl syntax
3. **Consistent latency**: p95 < 2x p50 (no outliers)
4. **Concise output**: <150 tokens average (no rambling)

### Warning Signs

- **Low JSON validity** (<90%): Model doesn't follow JSON format well
- **Low command correctness** (<85%): Generates invalid kubectl commands
- **High latency variance**: p95 >> p50 (unreliable performance)
- **Verbose output** (>250 tokens): Model generates unnecessary text

### Tradeoffs

**3B models:**
- ✅ Fast inference (1.5-2.5s)
- ✅ Low memory (~4-6GB)
- ❌ Lower accuracy (85-90%)

**7B models:**
- ✅ Good accuracy (95-98%)
- ✅ Reasonable speed (2-4s)
- ✅ Moderate memory (~8-12GB)
- ✅ **Best balance** for most use cases

**13B+ models:**
- ✅ Highest accuracy (96-99%)
- ✅ Sometimes faster (OLMo-2 is optimized)
- ❌ Slower in general (3-6s)
- ❌ Higher memory (~16-24GB)

## Using Benchmark Results

### For Chat Interface

The chat interface uses the same planner, so benchmark results apply:

```bash
# Use the fastest accurate model (OLMo-2)
python -m agent.cli --model mlx-community/OLMo-2-1124-13B-Instruct-4bit

# Use the most balanced model (Mistral-7B)
python -m agent.cli --model mlx-community/Mistral-7B-Instruct-v0.3-4bit

# Use the smallest model (Llama-3.2-3B)
python -m agent.cli --model mlx-community/Llama-3.2-3B-Instruct-4bit
```

### For Server Mode

Pre-load the best model for your use case:

```bash
# For Claude Code integration (prioritize speed + accuracy)
python -m agent.server --model mlx-community/OLMo-2-1124-13B-Instruct-4bit --preload

# For production (balanced)
python -m agent.server --model mlx-community/Mistral-7B-Instruct-v0.3-4bit --preload
```

### For Python API

Set in `.env`:
```bash
MODEL_ID=mlx-community/Mistral-7B-Instruct-v0.3-4bit
```

Or specify in code:
```python
from agent.plan import MLXPlanner

planner = MLXPlanner(model_id="mlx-community/OLMo-2-1124-13B-Instruct-4bit")
```

## Advanced Usage

### Custom Decoding Parameters

Edit `bench_models.py` to test different decoding settings:

```python
# Current settings
sampler = make_sampler(temp=0.2, top_p=0.9)
repetition_penalty = make_repetition_penalty(1.1)
DECODING = dict(max_tokens=256, sampler=sampler, logits_processors=[repetition_penalty])

# Try more deterministic (for higher accuracy)
sampler = make_sampler(temp=0.0, top_p=1.0)  # Greedy decoding

# Try more creative (for variety)
sampler = make_sampler(temp=0.7, top_p=0.95)
```

### Subset Testing

Test on specific intent types:

```python
# In prompts.json, filter to specific intents
prompts = [p for p in prompts if p["intent"] == "restart"]
```

Or use --limit with --shuffle for random sampling:
```bash
python bench_models.py --limit 50 --shuffle
```

### Debug Failed Cases

```bash
# Enable debug logging
python bench_models.py --debug-log debug.log

# View failures
grep "failed" debug.log
grep "Sample" debug.log
```

## Files

```
benchmark/
├── README.md                    # This file
├── bench_models.py              # Main benchmark script
├── models.yaml                  # Models to test
├── prompts.json                 # Test cases (226 samples)
├── build_prompts.py             # Regenerate prompts from TSV
├── deployments.tsv              # Real deployment names
├── statefulsets.tsv             # Real statefulset names
├── convert_13b.sh               # Helper for converting 13B models
├── run_YYYY-MM-DD_results.csv   # Detailed results
├── run_YYYY-MM-DD_summary.md    # Aggregated metrics
└── models/                      # Local converted models
    ├── Mistral-7B-Instruct-v0.3-4bit-mlx/
    └── OLMo-2-1124-13B-Instruct-4bit-mlx/
```

## Troubleshooting

### Model Download Fails

```bash
# Check HuggingFace Hub
huggingface-cli download mlx-community/MODEL-NAME

# Or use web browser to verify model exists:
# https://huggingface.co/mlx-community/MODEL-NAME
```

### Out of Memory

```bash
# Use smaller models
# Edit models.yaml, comment out 13B+ models

# Or use 4-bit quantization instead of 8-bit
- mlx-community/Mistral-7B-Instruct-v0.3-4bit  # Use this
# - mlx-community/Mistral-7B-Instruct-v0.3-8bit  # Not this
```

### Benchmark Takes Too Long

```bash
# Run on subset
python bench_models.py --limit 20

# Or test one model at a time
# Edit models.yaml to include only one model
```

### JSON Extraction Fails

Check `--debug-log` output for raw model responses:

```bash
python bench_models.py --limit 5 --debug-log debug.log
cat debug.log
```

Common issues:
- Model generates markdown code blocks (```json)
- Model adds explanatory text before/after JSON
- Model uses incorrect JSON structure

## Contributing

To add new test cases:

1. Add real deployments to `deployments.tsv`:
   ```tsv
   namespace	name	selector
   prod	api	app=api
   ```

2. Regenerate prompts:
   ```bash
   python build_prompts.py
   ```

3. Run benchmark:
   ```bash
   python bench_models.py
   ```

## See Also

- `agent/plan.py` - MLX planner implementation
- `agent/config.py` - Default decoding parameters
- `docs/performance.md` - Performance optimization guide
- `docs/CHAT_INTERFACE.md` - Chat interface model selection

## Benchmark Validity

**Status: ✅ VALID FOR CHAT INTERFACE**

The benchmarks test the `MLXPlanner` component which is shared across:
- ✅ Python API (`k8s_exec` tool)
- ✅ Server mode
- ✅ Chat interface (command generation)
- ⚠️ Chat interface (Q&A uses same model but different prompts)

**What's tested:**
- JSON output generation
- kubectl command syntax
- Latency and throughput
- Token efficiency

**What's NOT tested:**
- Natural language parsing (chat-specific)
- Conversational Q&A quality
- Session management
- TUI performance

For end-to-end chat testing, use the chat interface directly.
