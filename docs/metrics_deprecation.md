# Metrics CSV Deprecation (Planned)

Stage: Dual-write active (events + CSV). This document tracks the staged removal of legacy metrics CSV files.

Legacy Artifacts:
- logs/metrics_detailed.csv (primary detailed rows)
- logs/metrics.csv (older summary form, fallback)
- logs/dynamic_test_*.csv (scenario test outputs — remain for now)

Replacement Channel:
- Structured event: `metrics.generation.detail` (see metrics_events.md)
- Correlation event: `runtime.step` emitted at the beginning of each agent loop iteration (links step_id to all subsequent metrics)

Motivation:
- CSV fragile for schema evolution (column drift, missing headers)
- Hard to enrich (nested fields flattened awkwardly)
- No explicit correlation boundary across multi-source logs

Staging Plan:
1. (DONE) Dual-write detailed generation metrics to CSV + event.
2. (IN PROGRESS) Document schema & deprecation (this file + metrics_events.md).
3. (PENDING) Introduce env flag `ONT_DISABLE_METRICS_CSV=1` to stop writing CSV while keeping events.
4. (PENDING) Update visualization scripts to consume events (JSONL export or direct adapter) — provide transitional CLI.
5. (PENDING) Default-disable CSV in new runs; retain opt-in `ONT_ENABLE_METRICS_CSV=1` for limited grace period.
6. (PENDING) Final removal of CSV writer paths and cleanup of readers.

Consumer Migration Guidance:
- Prefer subscribing to structured log sink (file adapter JSON lines or central collector) and filtering by `event == "metrics.generation.detail"`.
- Aggregate novelty/surprise/curiosity distributions from events; prefix stats fields remain identical.
- Use `step_id` across `runtime.step` and metrics events for multi-event join.

Open Questions:
- Retain dynamic_test_*.csv or convert to `metrics.test_scenario.detail` events?
- Introduce periodic aggregate event `metrics.window.aggregate` to reduce post-processing cost?

Change Log:
- 2025-09-07: Initial deprecation note created.
