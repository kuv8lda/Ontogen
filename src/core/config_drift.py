"""Config Drift Detector: хеширует важные конфигурационные ключи при старте,
логирует config.drift.detected при runtime изменении env."""
import hashlib
import os
from typing import Dict, Optional
from src.core.logging_bootstrap import get_logger

logger = get_logger()

_BASELINE_HASH: Optional[str] = None
_TRACKED_KEYS = [
    'ONT_GEN_MAPPING_V2',
    'ONT_SURPRISE_PORT_ENABLED',
    'ONT_METRICS_UNIFIED_ENABLE',
    'ONT_ENABLE_SEMANTIC_EMB',
    'ONT_MULTILAYER_DECAY_ENABLE',
    'ONT_TRUST_VALENCE_BUFFER',
    'SEMANTIC_NOVELTY_ALPHA',
    'MEMORY_STORE_MIN_NOVELTY',
    'EMOTION_DECAY_FAST',
    'MOOD_DECAY_SLOW',
]


def _compute_hash(keys: list[str]) -> str:
    """Вычисляет SHA256 хеш от конкатенации key=value для отслеживаемых ключей."""
    parts = []
    for k in sorted(keys):
        val = os.getenv(k, '')
        parts.append(f"{k}={val}")
    combined = '|'.join(parts)
    return hashlib.sha256(combined.encode('utf-8')).hexdigest()


def capture_baseline() -> str:
    """Захватывает baseline хеш конфигурации при старте."""
    global _BASELINE_HASH
    _BASELINE_HASH = _compute_hash(_TRACKED_KEYS)
    logger.info('config.baseline.captured', extra={'hash': _BASELINE_HASH[:8]})
    return _BASELINE_HASH


def check_drift() -> bool:
    """Проверяет drift конфигурации. Возвращает True если обнаружен drift."""
    if _BASELINE_HASH is None:
        logger.warning('config.drift.check_before_baseline')
        return False
    current = _compute_hash(_TRACKED_KEYS)
    if current != _BASELINE_HASH:
        logger.warning('config.drift.detected', extra={
            'baseline': _BASELINE_HASH[:8],
            'current': current[:8]
        })
        return True
    return False


def get_baseline_hash() -> Optional[str]:
    """Возвращает baseline хеш (для тестов)."""
    return _BASELINE_HASH


def reset_baseline():
    """Сбрасывает baseline (для тестов)."""
    global _BASELINE_HASH
    _BASELINE_HASH = None
