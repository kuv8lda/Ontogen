"""Embedding provider adapters.

Phase: Introduced with Task 33.

Contains lightweight, dependency-optional providers implementing the EmbeddingProvider port:
- HashEmbeddingProvider: deterministic numeric hashing (fallback / tests / degraded mode).
- TransformersEmbeddingProvider (lazy, optional): uses a transformers model (if installed).
- SentenceTransformerEmbeddingProvider (lazy, optional): for semantic richness (if installed).

Selection logic (future): factory can decide based on config/env.
"""
from __future__ import annotations
from typing import List, Optional
import logging
from .ports import EmbeddingProvider

logger = logging.getLogger('ontogen.embedding')

class HashEmbeddingProvider:
    """Deterministic fallback embedding via hashing.

    NOT semantic; only for tests, degraded mode, or feature gates.
    Produces fixed-length vector of floats in [0,1].
    """
    def __init__(self, size: int = 384):
        self.size = int(size)
        if self.size <= 0:
            raise ValueError('size must be > 0')

    def embed(self, text: str) -> List[float]:  # type: ignore[override]
        h = abs(hash(text))
        out: List[float] = []
        mask = (1 << 64) - 1
        for i in range(self.size):
            # rotate & mix
            v = (h >> (i * 7)) ^ (h << (i * 3))
            v &= mask
            out.append((v % 1000003) / 1000003.0)
        return out

class TransformersEmbeddingProvider:
    """Embedding via hidden states of a transformers causal LM tokenizer+model.

    Lazy-loads on first call. Optional dependency.
    """
    def __init__(self, model_name: str = 'gpt2', layer: int = -1, pool: str = 'mean'):
        self.model_name = model_name
        self.layer = layer
        self.pool = pool
        self._tok = None
        self._model = None
        self._available = None

    def _ensure_loaded(self) -> bool:
        if self._available is False:
            return False
        if self._tok is not None and self._model is not None:
            return True
        try:  # optional deps
            from transformers import AutoTokenizer, AutoModel
            import torch  # noqa
        except Exception as e:  # pragma: no cover - environment dependent
            logger.debug('transformers unavailable for embedding: %s', e)
            self._available = False
            return False
        try:
            self._tok = AutoTokenizer.from_pretrained(self.model_name)
            self._model = AutoModel.from_pretrained(self.model_name)
            self._model.eval()
            self._available = True
            return True
        except Exception as e:  # pragma: no cover
            logger.warning('Failed to load transformers model %s: %s', self.model_name, e)
            self._available = False
            return False

    def embed(self, text: str) -> List[float]:  # type: ignore[override]
        if not self._ensure_loaded():
            raise RuntimeError('transformers backend not available')
        assert self._tok is not None and self._model is not None
        import torch  # type: ignore
        toks = self._tok(text, return_tensors='pt', truncation=True, max_length=256)
        with torch.no_grad():
            out = self._model(**toks, output_hidden_states=True)
        hs = out.hidden_states[self.layer]
        if self.pool == 'mean':
            vec = hs.mean(dim=1).squeeze()
        else:
            vec = hs[:, 0, :].squeeze()
        return vec.cpu().numpy().tolist()  # type: ignore

class SentenceTransformerEmbeddingProvider:
    """Embedding using sentence-transformers library (if installed)."""
    def __init__(self, model_name: str = 'sentence-transformers/all-MiniLM-L6-v2'):
        self.model_name = model_name
        self._model = None
        self._available: Optional[bool] = None

    def _ensure_loaded(self) -> bool:
        if self._available is False:
            return False
        if self._model is not None:
            return True
        try:
            from sentence_transformers import SentenceTransformer
        except Exception as e:  # pragma: no cover
            logger.debug('sentence-transformers unavailable: %s', e)
            self._available = False
            return False
        try:
            self._model = SentenceTransformer(self.model_name)
            self._available = True
            return True
        except Exception as e:  # pragma: no cover
            logger.warning('Failed to load sentence-transformer %s: %s', self.model_name, e)
            self._available = False
            return False

    def embed(self, text: str) -> List[float]:  # type: ignore[override]
        if not self._ensure_loaded():
            raise RuntimeError('sentence-transformers backend not available')
        assert self._model is not None
        emb = self._model.encode([text], normalize_embeddings=False)[0]
        return emb.tolist()

__all__ = [
    'EmbeddingProvider',
    'HashEmbeddingProvider',
    'TransformersEmbeddingProvider',
    'SentenceTransformerEmbeddingProvider',
]
