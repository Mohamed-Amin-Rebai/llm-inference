# Deployment manifests

This directory will contain Kubernetes deployment resources for Project 2.

- `base/`: common namespace, configuration, and resource defaults
- `kserve/`: KServe `InferenceService` resources
- `llm-d/`: routing and multi-replica serving resources

Start with a single vLLM replica and add KServe and llm-d incrementally after
the standalone vLLM API has been verified.
