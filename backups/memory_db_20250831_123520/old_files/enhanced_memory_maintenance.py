import chromadb
from datetime import datetime
import os


def deep_clean_memory():
    """Проверяет память на абстрактные/повреждённые записи (без удаления)."""
    print("🧹 ГЛУБОКАЯ ПРОВЕРКА ПАМЯТИ ОНТОГЕНА")
    try:
        from config import MEMORY_DB_PATH
        client = chromadb.PersistentClient(path=MEMORY_DB_PATH)
        collection = client.get_collection('ontogen_experiences')
    except Exception:
        print("Коллекция ontogen_experiences не найдена или Chroma отсутствует")
        return

    items = collection.get()
    ids = items.get('ids', [])
    docs = items.get('documents', [])

    abstract_patterns = ['олобкаро', 'лу', 'колобок', 'сказк', 'абстракт']
    # Используем raw-строки, чтобы не вызывать UnicodeEscape
    corrupted_markers = [r'\x', r'\u', r'\x00']

    potential = []
    for i, doc in enumerate(docs):
        text = (doc or '')
        tl = text.lower()
        if any(p in tl for p in abstract_patterns) or any(m in text for m in corrupted_markers) or len(text.strip()) < 5:
            potential.append((ids[i] if i < len(ids) else None, text[:120]))

    print(f"Проверка завершена. Найдено потенциальных проблемных записей: {len(potential)} (не удалено)")
    for pid, snippet in potential[:20]:
        print(f" - {pid}: {snippet}")


def create_safe_mode_files():
    """Генерирует легкие файлы safe_environment.py и safe_core_extension.py (не инвазивно)."""
    safe_env = """# safe_environment.py
import random

class SafeWorld:
    def __init__(self):
        self.calm_scenes = [
            "Тихий сад с цветущими вишнями.",
            "Спокойное горное озеро.",
            "Уютная комната с камином.",
            "Тихий пляж у океана.",
            "Библиотека со старинными книгами."
        ]

    def get_observation(self, agent_id):
        return random.choice(self.calm_scenes)

    def step(self, agent_id, action_text):
        return "Я чувствую спокойствие и умиротворение."
"""

    safe_core = """# safe_core_extension.py
from safe_environment import SafeWorld

class SafeOntogenSystem:
    def __init__(self, original_system):
        self.original = original_system
        self.safe_world = SafeWorld()
        self.safe_mode = False

    def enable_safe_mode(self, reason=""):
        self.safe_mode = True
        if hasattr(self.original, 'internal_state'):
            self.original.internal_state.update({"trust": 0.8, "arousal": 0.2, "valence": 0.7, "focus": "self"})

    def disable_safe_mode(self):
        self.safe_mode = False
"""

    with open('safe_environment.py', 'w', encoding='utf-8') as f:
        f.write(safe_env)
    with open('safe_core_extension.py', 'w', encoding='utf-8') as f:
        f.write(safe_core)
    print('Созданы: safe_environment.py, safe_core_extension.py')


def create_recovery_script():
    content = """#!/usr/bin/env python3
import chromadb
import os
from datetime import datetime

def emergency_recovery():
    from config import MEMORY_DB_PATH
    client = chromadb.PersistentClient(path=MEMORY_DB_PATH)
    try:
        client.delete_collection('ontogen_experiences')
    except Exception:
        pass
    client.get_or_create_collection('ontogen_experiences', metadata={'description':'recovered'})
    print('Recovery: done')

if __name__ == '__main__':
    emergency_recovery()
"""

    with open('ontogen_recovery.py', 'w', encoding='utf-8') as f:
        f.write(content)
    print('Создан скрипт ontogen_recovery.py')


if __name__ == '__main__':
    deep_clean_memory()
    create_safe_mode_files()
    create_recovery_script()
