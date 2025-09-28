"""Hexagonal Architecture Ports (Phase 1 Draft)

Это минимальный набор протоколов (контрактов), отделяющий домен/оркестрацию от конкретных адаптеров.
Имена намеренно стабильны. Изменения только через PR с обновлением Risk Mitigation документа.

Статус: DRAFT (Phase 1). Не использовать для агрессивного рефакторинга пока не завершены задачи 15–18.
"""
from __future__ import annotations
from typing import Protocol, runtime_checkable, Iterable, Sequence, Mapping, Any, Optional, List, Dict

JsonDict = Dict[str, Any]

@runtime_checkable
class BrainBackend(Protocol):
    """Интерфейс минимального языкового backend.

    Ответственность: приём промпта и параметров, генерация текста и метаданных (опционально).
    Ничего не знает о памяти, intrinsic reward и т.д.
    """
    generation_mode: str
    last_surprise: Optional[float]
    last_surprise_source: str
    last_surprise_reason: str

    def set_generation_mode(self, mode: str) -> None: ...
    def get_generation_params(self, input_length: int, internal_state: Optional[JsonDict] = None) -> JsonDict: ...
    def think(self, observation: str, memory_context: str = "", internal_state: Optional[JsonDict] = None, step_id: Optional[str] = None) -> str: ...

@runtime_checkable
class MemoryPort(Protocol):
    """Унифицированный интерфейс хранилища воспоминаний."""
    def add_memory(self, text: str, metadata: Optional[JsonDict] = None, embedding: Optional[List[float]] = None) -> str: ...
    def retrieve_memories(self, query_text: Optional[str] = None, n_results: int = 3, where: Optional[JsonDict] = None, query_embedding: Optional[List[float]] = None) -> List[JsonDict]: ...
    def get_recent_memories(self, n_results: int = 5, speaker: Optional[str] = None) -> List[JsonDict]: ...
    def clear_memory(self) -> None: ...
    # Новизна – опционально (не все реализации обязаны поддерживать):
    def get_novelty(self, query_text: str, prefer: str = 'auto', n_results: int = 3) -> float: ...

@runtime_checkable
class WorldPort(Protocol):
    """Интерфейс окружения (мир, симуляция)."""
    def get_observation(self, agent_id: str) -> str: ...
    def step(self, agent_id: str, action_text: str) -> str: ...
    def add_event(self, event_text: str) -> str: ...

@runtime_checkable
class PromptBuilderPort(Protocol):
    """Формирование промпта из наблюдения, памяти и контекста."""
    def build(self, observation: str, memory_context: str, *, step_id: Optional[str] = None) -> str: ...

@runtime_checkable
class ResponseCleanerPort(Protocol):
    """Очистка/нормализация текста модели."""
    def clean(self, full_response: str, prompt: str) -> str: ...

@runtime_checkable
class LoggingPort(Protocol):
    """Адаптер наблюдаемости: запись метрик, событий, отладочных строк.

    Domain / Application слой опирается только на эти методы.
    Реализации: CSV, stdout, structured JSON, внешние сервисы.
    """
    def log_metric_row(self, row: Mapping[str, Any]) -> None: ...
    def log_dynamics_row(self, row: Mapping[str, Any]) -> None: ...
    def debug(self, msg: str, *args: Any, **kwargs: Any) -> None: ...
    def info(self, msg: str, *args: Any, **kwargs: Any) -> None: ...
    def warning(self, msg: str, *args: Any, **kwargs: Any) -> None: ...
    def error(self, msg: str, *args: Any, **kwargs: Any) -> None: ...

@runtime_checkable
class EmbeddingProvider(Protocol):
    """Поставщик векторных представлений текста.

    Минимальные гарантии:
    - Детминированность для одинакового входа при неизменной конфигурации.
    - Возврат списка float (линейная структура) либо выброс исключения.
    - Не хранит глобальное состояние, влияющее на воспроизводимость (кроме кэша)."""
    def embed(self, text: str) -> List[float]: ...

@runtime_checkable
class SurprisalPort(Protocol):
        """Порт вычисления surprisal / prediction error.

        Ответственность:
        - Принять последовательность токенов (или текст + опционально логпробы, если уже посчитаны backend'ом)
        - Вернуть нормализованную величину surprisal (0..1 или None при невозможности)
        - Обозначить источник и причину (для диагностики и метрик)

        Минимальный контракт метода compute:
        compute(tokens: List[str], logprobs: Optional[List[float]] = None, *, meta: Optional[JsonDict] = None) -> JsonDict
        Возвращает словарь вида:
            {
                'value': Optional[float],
                'source': str,             # e.g. 'backend_logprobs' | 'approx_char_entropy'
                'reason': str              # 'ok' | 'no_logprobs' | 'error:<type>'
            }
        """
        def compute(self, tokens: List[str], logprobs: Optional[List[float]] = None, *, meta: Optional[JsonDict] = None) -> JsonDict: ...


# --- Optional helper factory protocols (будут расширены позднее) ---

@runtime_checkable
class BrainBackendFactory(Protocol):
    def create(self, kind: str, **kwargs: Any) -> BrainBackend: ...

@runtime_checkable
class MemoryFactory(Protocol):
    def create(self, **kwargs: Any) -> MemoryPort: ...

__all__ = [
    'BrainBackend', 'MemoryPort', 'WorldPort', 'PromptBuilderPort', 'ResponseCleanerPort', 'LoggingPort',
    'EmbeddingProvider', 'SurprisalPort', 'BrainBackendFactory', 'MemoryFactory'
]
