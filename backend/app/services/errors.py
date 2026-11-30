class LLMUnavailableError(RuntimeError):
    """Raised when the LLM backend cannot serve a request."""
