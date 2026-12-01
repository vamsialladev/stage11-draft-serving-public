"""Stage 11's serving gateway (M4): one front door for the draft step's model calls.

OpenAI-compatible in and out, so the same gateway fronts llama-server on CPU (local, behaviour only), vLLM on a GPU
(M6) or anything else that speaks `/v1/chat/completions`. It adds what a platform owner needs in front of a model:
API keys, a rate limit per key, a bounded queue that answers 429 / 503 with `Retry-After`, a deadline per request,
cancellation that reaches the backend, traces without content, and a fallback. Simulated engagement, synthetic data.
"""
