# Decisions
- D1: KServe InferenceService (Standard mode), then llm-d added separately (option A).
- D2: One GPU shared by all replicas. Scaling gains are not demonstrable on this machine.
- D3: Keep thinking mode (template forces <think>, no switch). Check later for a non-thinking checkpoint. If none exists, keep thinking mode and record why.
- D4: LLMInferenceService (option B) not used now. Revisit with pinned versions.
