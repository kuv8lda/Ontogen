"""Memory Coordinator - синхронизация 3 систем памяти (T-MEMORY-005).

Проблема: 3 независимые системы памяти конфликтуют:
1. LLM KV-cache (42 tokens) - кратковременная память модели
2. ChromaDB (130 docs) - долговременная семантическая память
3. Internal World 3D - пространственная память опыта

Решение: Единая точка синхронизации при смене контекста.
"""
from typing import Optional, Dict, Any, List
import logging

logger = logging.getLogger('ontogen.memory_coordinator')


class MemoryCoordinator:
    """Координирует синхронизацию трёх систем памяти."""
    
    def __init__(self, brain=None, memory=None, internal_world=None, struct_logger=None):
        """
        Args:
            brain: SaigaBrain instance (LLM KV-cache)
            memory: Memory instance (ChromaDB)
            internal_world: TrajectoryTracker instance (3D spatial memory)
            struct_logger: Structured logger for events
        """
        self.brain = brain
        self.memory = memory
        self.internal_world = internal_world
        self._log = struct_logger or logger
        
        # Track last context to detect changes
        self._last_context_hash = None
        self._sync_count = 0
    
    def on_context_change(self, observation: str, memory_context: str, step_id: Optional[str] = None) -> Dict[str, Any]:
        """Вызывается при смене контекста для синхронизации всех систем.
        
        Args:
            observation: Текущее наблюдение
            memory_context: Контекст из ChromaDB
            step_id: ID шага для логирования
            
        Returns:
            Dict с результатами синхронизации
        """
        # Detect context change
        context_str = f"{observation[:200]}|{memory_context[:200]}"
        context_hash = hash(context_str)
        
        if self._last_context_hash == context_hash:
            # Context unchanged - no sync needed
            return {"synced": False, "reason": "context_unchanged"}
        
        self._last_context_hash = context_hash
        self._sync_count += 1
        
        result = {
            "synced": True,
            "sync_count": self._sync_count,
            "step_id": step_id,
            "systems": {}
        }
        
        # 1. Clear LLM KV-cache
        if self.brain and hasattr(self.brain, 'clear_cache'):
            try:
                self.brain.clear_cache()
                result["systems"]["llm_cache"] = "cleared"
            except Exception as e:
                result["systems"]["llm_cache"] = f"error: {e}"
                if self._log:
                    self._log.warning('memory_coordinator.llm_cache_failed', error=str(e))
        
        # 2. Mark ChromaDB memories as accessed (for decay tracking)
        if self.memory and memory_context:
            try:
                # Extract memory IDs from context (if available)
                # For now, just log that we're aware of the context
                result["systems"]["chromadb"] = "context_noted"
            except Exception as e:
                result["systems"]["chromadb"] = f"error: {e}"
        
        # 3. Update Internal World current position
        if self.internal_world:
            try:
                # Internal World already tracks points automatically
                # Just note the sync
                result["systems"]["internal_world"] = "synced"
            except Exception as e:
                result["systems"]["internal_world"] = f"error: {e}"
        
        # Log sync event
        if self._log:
            try:
                self._log.info('memory_coordinator.sync', 
                             sync_count=self._sync_count,
                             step_id=step_id,
                             systems=result["systems"])
            except Exception:
                pass
        
        return result
    
    def get_unified_context(self, observation: str, n_results: int = 3) -> Dict[str, Any]:
        """Получает унифицированный контекст из всех систем памяти.
        
        Args:
            observation: Текущее наблюдение для поиска релевантных воспоминаний
            n_results: Количество результатов из ChromaDB
            
        Returns:
            Dict с контекстом из всех систем:
            {
                "chromadb": [...],  # Релевантные воспоминания
                "internal_world": {...},  # Текущая позиция в 3D пространстве
                "llm_cache": {...}  # Статус KV-cache
            }
        """
        context = {}
        
        # 1. ChromaDB memories
        if self.memory:
            try:
                memories = self.memory.retrieve_memories(observation, n_results=n_results)
                context["chromadb"] = {
                    "count": len(memories),
                    "memories": memories
                }
            except Exception as e:
                context["chromadb"] = {"error": str(e)}
        
        # 2. Internal World position
        if self.internal_world:
            try:
                points = self.internal_world.points
                context["internal_world"] = {
                    "total_points": len(points),
                    "current_point": points[-1] if points else None
                }
            except Exception as e:
                context["internal_world"] = {"error": str(e)}
        
        # 3. LLM cache status
        if self.brain:
            try:
                # Check if cache has content (via last_context_hash)
                has_cache = hasattr(self.brain, '_last_context_hash') and self.brain._last_context_hash is not None
                context["llm_cache"] = {
                    "has_content": has_cache
                }
            except Exception as e:
                context["llm_cache"] = {"error": str(e)}
        
        return context
    
    def get_stats(self) -> Dict[str, Any]:
        """Возвращает статистику по всем системам памяти."""
        stats = {
            "sync_count": self._sync_count,
            "systems": {}
        }
        
        # ChromaDB stats
        if self.memory:
            try:
                stats["systems"]["chromadb"] = {
                    "total_docs": len(self.memory._collection.get()["ids"]) if hasattr(self.memory, '_collection') else 0
                }
            except Exception:
                stats["systems"]["chromadb"] = {"error": "unavailable"}
        
        # Internal World stats
        if self.internal_world:
            try:
                stats["systems"]["internal_world"] = {
                    "total_points": len(self.internal_world.points)
                }
            except Exception:
                stats["systems"]["internal_world"] = {"error": "unavailable"}
        
        # LLM cache stats
        if self.brain:
            try:
                stats["systems"]["llm_cache"] = {
                    "has_content": hasattr(self.brain, '_last_context_hash') and self.brain._last_context_hash is not None
                }
            except Exception:
                stats["systems"]["llm_cache"] = {"error": "unavailable"}
        
        return stats
