# Metrics Events Schema (Stage 1)

This document defines the structured logging schema for generation metrics introduced in Task 17 (Stage 1 dual-write).

Event: `metrics.generation.detail`
Source: `saiga_backend.py` (per generation, alongside legacy `logs/metrics_detailed.csv`).

Fields:
- event: constant string `metrics.generation.detail`.
- ts: ISO8601 timestamp (local now, future: consider UTC normalization) .
- backend: backend identifier (`saiga`).
- step_id: string step identifier or empty if not available.
- model: model/pretrained path identifier.
- surprise: float or null (prediction surprisal) .
- surprise_source: source of surprisal computation.
- surprise_reason: status/reason (ok, invalid_eval_logprobs, etc.).
- prefix_match_count: int count of prompt prefix matches.
- prefix_snippet: truncated prefix context (<=2000 chars).
- token_count: number of tokens with logprobs collected.
- token_logprob_mean: float or null mean token logprob.
- gen_params: object (dict) generation parameter snapshot.

Rationale:
- Mirrors CSV columns for one-to-one parity.
- Adds `backend` for multi-backend future.
- Leaves room to add runtime_ms, latency_breakdown in Stage 2.

Backward Compatibility:
- CSV remains authoritative until visualization scripts adopt events.
- Removal controlled by future env flag `ONT_DISABLE_METRICS_CSV` (not yet implemented).

Next Steps (Stage 2 / future tasks):
1. Update visualization tools to read JSONL or aggregated event store.
2. Add optional latency timing instrumentation (runtime_ms).
3. Introduce aggregation event (metrics.generation.aggregate) for periodic summaries.
4. Implement env flag to disable CSV writes.
5. Deprecate metrics_detailed.csv and update README accordingly.

Change Log:
- 2025-09-07: Initial creation (dual-write introduced).
