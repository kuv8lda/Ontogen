"""
HOTFIX: Исправление критических проблем памяти

Применить: python HOTFIX_MEMORY.py
"""

import os
import sys

# Патч 1: Очистка LLM cache
PATCH_SAIGA_CACHE = """
    def clear_cache(self):
        '''Очистить KV-cache модели для предотвращения prefix matching'''
        try:
            if hasattr(self, 'llm') and self.llm:
                # Сброс состояния llama_cpp
                self.llm.reset()
                if self._log:
                    self._log.info('llm.cache.cleared')
        except Exception as e:
            if self._log:
                self._log.warning('llm.cache.clear_failed', error=str(e))
"""

# Патч 2: Усиленная дедупликация
PATCH_MEMORY_DEDUP = """
    def _is_duplicate_by_embedding(self, text: str, threshold: float = 0.95) -> bool:
        '''Проверка дубликата по cosine similarity эмбеддингов'''
        try:
            if not self._embedding_provider:
                return False
            
            # Получить эмбеддинг нового текста
            new_emb = self._embedding_provider.embed(text)
            if not new_emb:
                return False
            
            # Получить последние N воспоминаний
            recent = self.get_recent_memories(n_results=10)
            if not recent:
                return False
            
            # Проверить similarity с каждым
            for mem in recent:
                mem_text = mem.get('text', '')
                if not mem_text:
                    continue
                
                mem_emb = self._embedding_provider.embed(mem_text)
                if not mem_emb:
                    continue
                
                # Cosine similarity
                import numpy as np
                similarity = np.dot(new_emb, mem_emb) / (
                    np.linalg.norm(new_emb) * np.linalg.norm(mem_emb)
                )
                
                if similarity >= threshold:
                    try:
                        from .logging_bootstrap import get_logger
                        get_logger().info('memory.duplicate.embedding', 
                                        similarity=round(float(similarity), 4),
                                        threshold=threshold)
                    except:
                        pass
                    return True
            
            return False
        except Exception:
            return False
"""

# Патч 3: Поднять min_arousal
PATCH_AROUSAL = """
# В config.py изменить:
EMOTION_AROUSAL_MIN = 0.15  # Было 0.001 - слишком низко!

# В emotional_bounds.py:
def soft_bound(value, min_asymptote=0.15, max_asymptote=1.3):
    '''Мягкое ограничение с естественными границами'''
    import math
    
    # Нижняя граница через tanh
    if value < min_asymptote:
        excess = min_asymptote - value
        correction = min_asymptote * 0.2 * math.tanh(excess / min_asymptote)
        return min_asymptote - correction
    
    # Верхняя граница через tanh
    if value > max_asymptote:
        excess = value - max_asymptote
        correction = (2.0 - max_asymptote) * 0.2 * math.tanh(excess / (2.0 - max_asymptote))
        return max_asymptote + correction
    
    return value
"""

# Патч 4: Memory Coordinator
PATCH_COORDINATOR = """
class MemoryCoordinator:
    '''Координатор трёх систем памяти'''
    
    def __init__(self, chroma_memory, internal_world, brain):
        self.chroma = chroma_memory
        self.world = internal_world
        self.brain = brain
        self._last_context_hash = None
    
    def add_experience(self, text, embedding=None, emotional_state=None):
        '''Добавить опыт во все системы'''
        # 1. ChromaDB
        mem_id = self.chroma.add_memory(
            text,
            metadata={'emotional_state': emotional_state},
            embedding=embedding
        )
        
        if not mem_id:
            return None  # Дубликат или ошибка
        
        # 2. Internal World
        if self.world and embedding:
            point = self.world.add_point(
                topic_text=text[:100],
                embedding=embedding,
                metadata={'memory_id': mem_id}
            )
            if point:
                point.memory_id = mem_id
        
        # 3. Очистить LLM cache если контекст изменился
        context_hash = hash((text, str(emotional_state)))
        if context_hash != self._last_context_hash:
            self._clear_llm_cache()
            self._last_context_hash = context_hash
        
        return mem_id
    
    def retrieve(self, query, n_results=3):
        '''Извлечь из всех систем и объединить'''
        results = []
        
        # 1. ChromaDB semantic search
        chroma_results = self.chroma.retrieve_memories(query, n_results=n_results)
        results.extend(chroma_results)
        
        # 2. Internal World visible points
        if self.world:
            visible = self.world.get_accessible_points(threshold=0.3)
            for point in visible[:n_results]:
                if point.memory_id:
                    # Найти соответствующее воспоминание
                    mem = next((r for r in chroma_results 
                               if r.get('id') == point.memory_id), None)
                    if mem and mem not in results:
                        results.append(mem)
        
        # 3. Дедупликация по ID
        seen_ids = set()
        unique_results = []
        for r in results:
            rid = r.get('id')
            if rid and rid not in seen_ids:
                seen_ids.add(rid)
                unique_results.append(r)
        
        return unique_results[:n_results]
    
    def _clear_llm_cache(self):
        '''Очистить LLM cache'''
        try:
            if hasattr(self.brain, 'clear_cache'):
                self.brain.clear_cache()
        except:
            pass
"""

def apply_patches():
    """Применить все патчи"""
    print("🔧 Применение hotfix для памяти...")
    
    # Создать файлы патчей
    patches_dir = os.path.join(os.path.dirname(__file__), 'patches')
    os.makedirs(patches_dir, exist_ok=True)
    
    # Патч 1
    with open(os.path.join(patches_dir, 'saiga_cache.patch'), 'w') as f:
        f.write(PATCH_SAIGA_CACHE)
    
    # Патч 2
    with open(os.path.join(patches_dir, 'memory_dedup.patch'), 'w') as f:
        f.write(PATCH_MEMORY_DEDUP)
    
    # Патч 3
    with open(os.path.join(patches_dir, 'arousal_fix.patch'), 'w') as f:
        f.write(PATCH_AROUSAL)
    
    # Патч 4
    with open(os.path.join(patches_dir, 'memory_coordinator.py'), 'w') as f:
        f.write(PATCH_COORDINATOR)
    
    print("✅ Патчи созданы в patches/")
    print("\nСледующие шаги:")
    print("1. Добавить clear_cache() в src/core/saiga_backend.py")
    print("2. Добавить _is_duplicate_by_embedding() в src/core/memory.py")
    print("3. Изменить EMOTION_AROUSAL_MIN в config.py на 0.15")
    print("4. Создать src/core/memory_coordinator.py")
    print("\nИли запустить: python scripts/apply_hotfix.py")

if __name__ == '__main__':
    apply_patches()
