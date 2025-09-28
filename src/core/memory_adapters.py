"""Memory adapters implementing MemoryPort.

Phase 1: Non-invasive introduction. Wrap existing `Memory` (Chroma) implementation
behind the `MemoryPort` protocol so higher layers can depend on the port.

Also provide a lightweight in-process `InMemoryMemoryAdapter` useful for fast
unit tests that should not hit Chroma persistence / embedding libs.
"""
from __future__ import annotations
from typing import Optional, List, Dict, Any
from .ports import MemoryPort

try:
    from .memory import Memory as _ChromaMemory  # type: ignore
except Exception:  # pragma: no cover
    _ChromaMemory = None  # type: ignore

JsonDict = Dict[str, Any]

class ChromaMemoryAdapter(MemoryPort):
    """Adapter delegating to the existing persistent `Memory` implementation.

    Rationale:
      - Isolates direct dependency on chromadb & sentence-transformers.
      - Provides a stable surface so later we can swap storage or stub it in tests.
    """
    def __init__(self, collection_name: str = 'ontogen_experiences', path: Optional[str] = None, underlying: Optional[Any] = None):  # type: ignore[name-defined]
        if underlying is not None:
            self._impl = underlying
        else:
            if _ChromaMemory is None:
                raise RuntimeError('Chroma Memory implementation not available')
            self._impl = _ChromaMemory(collection_name=collection_name, path=path)

    # --- MemoryPort delegation ---
    def add_memory(self, text: str, metadata: Optional[JsonDict] = None, embedding: Optional[List[float]] = None) -> str:
        return self._impl.add_memory(text, metadata=metadata, embedding=embedding)

    def retrieve_memories(self, query_text: Optional[str] = None, n_results: int = 3, where: Optional[JsonDict] = None, query_embedding: Optional[List[float]] = None) -> List[JsonDict]:
        return self._impl.retrieve_memories(query_text=query_text, n_results=n_results, where=where, query_embedding=query_embedding)

    def get_recent_memories(self, n_results: int = 5, speaker: Optional[str] = None) -> List[JsonDict]:
        return self._impl.get_recent_memories(n_results=n_results, speaker=speaker)

    def clear_memory(self) -> None:
        self._impl.clear_memory()

    def get_novelty(self, query_text: str, prefer: str = 'auto', n_results: int = 3) -> float:  # optional path
        if hasattr(self._impl, 'get_novelty'):
            try:
                return float(self._impl.get_novelty(query_text, prefer=prefer, n_results=n_results))
            except Exception:
                return 0.0
        return 0.0

class InMemoryMemoryAdapter(MemoryPort):
    """Ephemeral in-process memory adapter for tests.

    Provides same shape as persistent adapter but stores items in a Python list.
    Novelty heuristic: fraction of unique characters not seen across existing texts
    (bounded [0,1]) — lightweight and deterministic.
    """
    def __init__(self):
        self._store: List[JsonDict] = []

    def add_memory(self, text: str, metadata: Optional[JsonDict] = None, embedding: Optional[List[float]] = None) -> str:  # type: ignore[override]
        import uuid, datetime
        if metadata is None:
            metadata = {}
        try:
            metadata.setdefault('timestamp', datetime.datetime.now(datetime.UTC).isoformat())
        except Exception:  # fallback если нет атрибута UTC в версии
            metadata.setdefault('timestamp', datetime.datetime.utcnow().isoformat())
        mem_id = str(uuid.uuid4())
        self._store.append({'text': text, 'metadata': metadata, 'id': mem_id, 'embedding': embedding})
        return mem_id

    def retrieve_memories(self, query_text: Optional[str] = None, n_results: int = 3, where: Optional[JsonDict] = None, query_embedding: Optional[List[float]] = None) -> List[JsonDict]:  # type: ignore[override]
        data = list(self._store)
        if query_text:
            # naive contains filter
            data = [m for m in data if query_text.lower() in (m['text'] or '').lower()]
        # ignore where/query_embedding for now (not required Phase 1 test path)
        return data[:n_results]

    def get_recent_memories(self, n_results: int = 5, speaker: Optional[str] = None) -> List[JsonDict]:  # type: ignore[override]
        data = list(self._store)
        if speaker:
            data = [m for m in data if m.get('metadata', {}).get('speaker') == speaker]
        # sort by iso timestamp if present
        def _key(m: JsonDict):
            ts = m.get('metadata', {}).get('timestamp')
            if not ts:
                return ''
            return ts
        data.sort(key=_key, reverse=True)
        return data[:n_results]

    def clear_memory(self) -> None:  # type: ignore[override]
        self._store.clear()

    def get_novelty(self, query_text: str, prefer: str = 'auto', n_results: int = 3) -> float:  # type: ignore[override]
        if not self._store:
            return 1.0
        existing = ''.join([m['text'] for m in self._store])
        if not existing:
            return 1.0
        new_chars = set([c for c in query_text])
        old_chars = set([c for c in existing])
        unseen = new_chars - old_chars
        # simple ratio
        try:
            ratio = len(unseen) / max(1, len(new_chars))
            if ratio < 0: ratio = 0.0
            if ratio > 1: ratio = 1.0
            return float(ratio)
        except Exception:
            return 0.0

__all__ = [
    'ChromaMemoryAdapter', 'InMemoryMemoryAdapter'
]
