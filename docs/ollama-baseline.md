# Ollama Local Baseline

- **Model**: `LiquidAI/lfm2.5-2.6b:latest`
- **Endpoint**: `http://localhost:11434/api/chat`
- **Settings**: `temperature=0.7`, `num_predict=128`, `warmup=2`, `requests_per_workload=20`
- **Host**: `Windows 10 (AMD64)`

## Latency & Throughput

| Workload | Requests (Errors) | TTFT p50 (ms) | TTFT p95 (ms) | Tokens/sec p50 | Tokens/sec p95 | Total Latency p50 (ms) | Total Latency p95 (ms) | Output Tokens p50 |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| short | 20 (0) | 12490.0 | 15090.8 | 10.5 | 10.8 | 12510.3 | 15090.8 | 128 |
| medium | 20 (0) | 11465.2 | 12637.7 | 11.7 | 12.2 | 11465.2 | 12637.7 | 128 |
| long | 20 (0) | 11660.1 | 13348.0 | 11.3 | 12.3 | 11660.1 | 13348.0 | 128 |

## Memory Usage

### `ollama ps`
```text
NAME                           ID              SIZE      PROCESSOR          CONTEXT    UNTIL              
LiquidAI/lfm2.5-2.6b:latest    83f596831da1    1.9 GB    53%/47% CPU/GPU    4096       4 minutes from now
```

### GPU (`nvidia-smi`)
```text
NVIDIA GeForce MX350, 850 MiB, 2048 MiB, 17 %
```

### Host Process RAM (`ollama*`)
```text
ProcessName WorkingSetMB
----------- ------------
ollama              40,4
ollama              20,1
ollama app        1073,3
```
