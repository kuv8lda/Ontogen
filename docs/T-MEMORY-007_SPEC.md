# T-MEMORY-007: Fix Empty Token Count After Retry

**Status**: IN PROGRESS  
**Priority**: P0 (Critical)  
**Estimated**: 2 hours  
**Started**: 2025-12-01

## Problem Statement

LLM generates successful text output, but token metadata is lost:
- `token_count: 0` (should be ~10-20)
- `token_logprob_mean: null` (should be float)
- `surprisal.unavailable` with `reason: "no_tokens"`

This breaks metacognition: agent cannot reflect on its own speech.

## Root Cause Analysis

**Symptom sequence from logs**:
```json
{"msg": "saiga.coerce_out", "out_type": "NoneType", "text_len": 0}
{"msg": "saiga.generate.retry", "reason": "empty_text_initial"}
{"msg": "saiga.raw_output", "length": 40}  // Text exists!
{"event": "metrics.generation.detail", "token_count": 0, "token_logprob_mean": null}
{"msg": "surprisal.unavailable", "reason": "no_tokens"}
```

**Hypothesis**: Retry path loses logprobs from successful generation.

## Investigation Steps

1. Read `saiga_backend.py` retry logic (~line 400-500)
2. Check if logprobs extracted after retry
3. Verify `out` object structure after successful retry
4. Trace token extraction path

## Expected Fix

Ensure retry path preserves:
- Token count from successful generation
- Logprobs array for surprise calculation
- Token metadata for metrics

## Success Criteria

After fix, logs should show:
```json
{"event": "metrics.generation.detail", "token_count": 15, "token_logprob_mean": -2.3}
{"msg": "surprisal.available", "source": "token_logprobs"}
```

## Testing

1. Run system, verify token_count > 0
2. Check surprisal source is "token_logprobs" not "none"
3. Verify metacognition receives token feedback

## Dependencies

- T-MEMORY-002 ✅ (logprobs enabled)
- T-MEMORY-001 ✅ (cache clearing)

## Notes

- Surprise currently comes from `eval_logits` (fallback), not real tokens
- This is why surprise=10.37 exists despite token_count=0
- Need to connect surprise to actual generated tokens
