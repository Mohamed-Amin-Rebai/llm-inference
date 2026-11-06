# LLM Inference Projects

This repository contains two related projects built around
`LiquidAI/LFM2.5-2.6B`:

1. **Local chatbot**: Next.js, FastAPI, and `langchain-ollama`, using the
   locally downloaded Ollama GGUF model.
2. **Kubernetes-native chatbot**: the same chat experience backed by the
   original Hugging Face safetensors model served by vLLM, KServe, and
   optionally llm-d.

The frontend is intentionally shared between both projects. Only the backend
adapter changes:

```text
Next.js Chat UI
        |
        v
FastAPI chat backend
        |
        +--> Ollama + langchain-ollama                 (Project 1)
        |
        +--> KServe -> llm-d -> vLLM replicas           (Project 2)
```

## Repository structure

```text
.
├── frontend/                 # Shared Next.js chat UI
│   ├── app/                  # App Router pages and global styles
│   ├── components/           # Chat UI components
│   └── public/               # Static assets
├── backend/                  # FastAPI service (implemented next)
│   ├── app/
│   │   ├── api/              # HTTP routes
│   │   ├── core/             # Settings and shared infrastructure
│   │   ├── models/           # Request/response schemas
│   │   └── services/         # Ollama and OpenAI-compatible adapters
│   └── tests/
├── deploy/                   # Kubernetes, KServe, and llm-d manifests
│   ├── base/
│   ├── kserve/
│   └── llm-d/
├── benchmarks/               # Reproducible load tests and result exports
├── docs/                     # Architecture and experiment notes
└── todo.txt                  # Original project notes
```

## Frontend

The frontend currently runs in **demo mode** so it can be developed before
the FastAPI service exists. It includes:

- Responsive chat interface
- Conversation history sidebar
- New-chat and clear-chat actions
- Streaming-style demo response
- Model/runtime status panel
- Inference metrics panel
- Backend connection status
- Keyboard-friendly message composer

Run it:

```powershell
cd frontend
npm install
npm run dev
```

Open <http://localhost:3000>.

When the backend is ready, replace the demo submit handler with a streaming
request to the FastAPI endpoint. Keep the frontend contract independent of
whether the backend uses Ollama or an OpenAI-compatible vLLM endpoint.

## Project 1: local development

### Target flow

```text
Next.js -> FastAPI -> langchain-ollama -> Ollama -> LFM2.5-2.6B GGUF
```

The first implementation should validate the chat contract, streaming UX,
prompt formatting, and baseline latency on one machine. Keep this deployment
simple; Kubernetes is not needed for Project 1.

## Project 2: Kubernetes-native serving

### Target flow

```text
Next.js -> FastAPI -> KServe InferenceService -> llm-d
                                             -> vLLM replica 1
                                             -> vLLM replica 2
```

Implement and validate it in stages:

1. Run the Hugging Face safetensors model directly with vLLM.
2. Verify the OpenAI-compatible chat and streaming APIs.
3. Package the single vLLM deployment for Kubernetes.
4. Add a KServe `InferenceService`, health checks, resources, and scaling.
5. Add a second vLLM replica and measure ordinary load balancing.
6. Add llm-d and compare routing behavior, including KV-cache-aware routing.

Do not assume that Ollama GGUF support guarantees vLLM support for the
original safetensors model. Verify the exact model architecture and chat
template with the selected vLLM version before adding KServe or llm-d.

## Benchmark plan

Use the same model revision, prompt corpus, generation limits, sampling
parameters, warm-up procedure, and hardware for each comparison:

- Standalone vLLM
- vLLM behind Kubernetes networking
- KServe with one replica
- KServe with multiple replicas
- KServe and llm-d with multiple replicas

Run at least 10 and 50 concurrent requests, and include short and long
input/output workloads. Record:

- Time to first token (TTFT)
- Inter-token latency and tokens per second
- End-to-end latency
- Request throughput and error rate
- GPU utilization and memory
- CPU and memory usage
- Replica count and queueing behavior

`nvidia aiperf` is the planned benchmark tool. Store raw results and the
environment metadata under `benchmarks/results/` when benchmarking begins.

## Collaboration and machine requirements

Project 1 can be developed and run locally on the application machine.
Project 2 should be reproducible on the GPU machine using pinned image,
model, CUDA, driver, Kubernetes, KServe, and vLLM versions. Machine-specific
values belong in environment files or deployment overlays, not in source code.

The initial Kubernetes target is one GPU and one vLLM replica. Add replicas,
tensor parallelism, or disaggregated serving only after the single-replica
baseline is working and measured.
