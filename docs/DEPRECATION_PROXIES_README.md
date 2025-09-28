# Proxy / Shim Files Deprecation Policy

This document formalizes the transition plan for legacy top-level proxy modules (`brain.py`, `memory.py`) toward a fully port-driven hexagonal architecture.

## Scope
- `brain.py`: thin compatibility layer re-exporting `src.core.brain.Brain` (or degraded stub if heavy deps missing).
- `memory.py`: legacy facade re-exporting `src.core.memory.Memory` + historical `_classify_intent` helper.

No new logic must be added to these files. They are stability shims only.

## Rationale
Historically scripts imported `from brain import Brain` and `from memory import Memory`. Direct removal would break user workflows and tests. We retain them short term while upstream code is migrated to ports/adapters.

## Deprecation Stages
1. (Current) Passive shim: re-export + fallback stub.
2. Add explicit runtime `DeprecationWarning` on first import (Task 22).
3. Introduce `from src.core import brain as brain_module` usage internally; forbid new imports from top-level proxies via guard (Task 13/20).
4. Update docs & examples to port-based construction (BrainBackend factories, MemoryPort adapter) and remove references to proxies.
5. Freeze: mark proxies as deprecated in release notes; no test should directly rely on them (replace with adapter injection).
6. Removal candidate (long term): retain only if external user scripts demand extended grace period.

## Responsibilities
- All new code MUST import real implementations via `src.core.*` or designated factory.
- Tests gradually refactored to construct via adapters / ports.
- Lint/guard script will flag fresh imports from proxies once Stage 3 is active.

## Anti-Goals
- No feature flags for proxies.
- No conditional behaviors beyond degraded dependency mode already present.

## Migration Checklist (Per Stage)
| Item | Stage | Done Criteria |
|------|-------|---------------|
| Deprecation warning emitted | 2 | First import logs warning once per process |
| Guard script forbids new proxy imports | 3 | CI fails when pattern detected |
| All internal modules updated | 4 | Grep shows 0 internal `^from (brain|memory) import` lines |
| Tests updated | 5 | Only adapter/port based construction present |

## Immediate Next Steps
- Implement Task 22: decorator or import-time warning in both proxies.
- Implement Task 13: draft dependency guard (regex + allowlist) (later integrated as Task 20).

## Removal Risk Assessment
Risk of early removal: breaking external automation relying on historical import style. Mitigated by multi-stage warning period and documentation.

## Notes
Degraded mode in `brain.py` (when transformers/torch absent) remains supported until EmbeddingProvider port (Tasks 33/41) fully replaces direct calls.

---
Owner: Architecture Lead
Status: Stage 1 (Passive shim)
