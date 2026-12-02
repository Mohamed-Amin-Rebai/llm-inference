# vLLM

Model: LiquidAI/LFM2.5-2.6B, safetensors, bf16, 5.02 GiB.
Image: vllm/vllm-openai:v0.34.0. Hardware: one RTX 4060 Ti 16 GB.

## Server flags (ServingRuntime vllm-lfm)

- --served-model-name=LiquidAI/LFM2.5-2.6B
- --max-model-len=4096 (context limit)
- --max-num-seqs=32
- --kv-cache-memory=1073741824 (1 GiB = 59,918 tokens)
- --enable-prefix-caching (64-token blocks)
- --enable-prompt-tokens-details
- --enforce-eager
- --reasoning-parser=qwen3
- --shutdown-timeout=60

## API

- OpenAI-compatible: /v1/models, /v1/chat/completions, /health, /metrics.
- Streaming works. First chunk is role assistant with empty content.
- Delta fields: reasoning and content.
- Metrics the llm-d router reads: num_requests_running,
  num_requests_waiting, kv_cache_usage_perc,
  prefix_cache_queries_total, prefix_cache_hits_total.

## Thinking mode

The chat template ends the prompt with the think tag and has no switch.
All benchmark output tokens are reasoning tokens, so TTFT is the time
to the first reasoning token. The UI waits for the answer: time to first
answer token equals thinking time (2 to 19 s, up to 45 s at the cap).
Decision D3: keep thinking mode, search for a non-thinking checkpoint.

## Measured results

Single stream: TTFT 40 to 50 ms, 44 to 47 tok/s. Start-up 50 to 60 s.
Benchmarks: aiperf 0.14.0, ISL 512, OSL 128, ignore_eos.

| Config (standalone, 1 replica) | c10 tok/s | c10 TTFT ms | c50 tok/s | c50 TTFT ms |
|---|---|---|---|---|
| max-num-seqs 32 | 344.7 | 643 | 720.5 | 3664 |
| max-num-seqs 64 | 346.7 | 627 | 944.3 | 1362 |

- 64 seqs: c50 throughput +31%, TTFT -63%. The queue, not KV memory,
  limits at 32 seqs. The cluster runtime still uses 32.
- Comparisons only count inside one session. Cross-session drift of
  about 10% is unexplained.
- Withdrawn claims: CUDA graphs +2 to 3%, k3s 1 to 3% faster.
- Output cap: OPENAI_MAX_TOKENS=2048. Hard prompts hit the cap after
  about 45 s with finish_reason length (decision D6).

## Not covered

- Tensor parallelism: one GPU, not possible and not tested.
- Sampling parameters: only temperature 0.7 and max_tokens were used.
- Quantization and speculative decoding: not tested.
- Error responses: HTTP 500 seen only during shutdown. No systematic
  test.
- Long-input and long-output workloads: not run.
