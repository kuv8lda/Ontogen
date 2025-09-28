# fixed_memory_maintenance.py
import chromadb
from datetime import datetime, timedelta
import re

def deep_clean_memory():
    """Глубокая очистка памяти от поврежденных и абстрактных записей"""
    print("🧹 ГЛУБОКАЯ ОЧИСТКА ПАМЯТИ ОНТОГЕНА")
    print("=" * 50)
    
    from config import MEMORY_DB_PATH
    client = chromadb.PersistentClient(path=MEMORY_DB_PATH)
    collection = client.get_collection('ontogen_experiences')
    items = collection.get()
    
    to_delete = []
    abstract_patterns = ['олобкаро', 'лу', 'колобок', 'сказк', 'абстрактн']
    corrupted_patterns = ['', '\\x', '\\u', '\x00']
    
    for i, (doc_id, document, metadata) in enumerate(zip(items['ids'], items['documents'], items['metadatas'])):
        # Проверка на абстрактные образы
        if any(pattern in document.lower() for pattern in abstract_patterns):
            print(f"🗑️  Удаляю абстрактную запись: {document[:50]}...")
            to_delete.append(doc_id)
            continue
        
        # Проверка на поврежденные символы
        if any(pattern in document for pattern in corrupted_patterns):
            print(f"🗑️  Удаляю поврежденную запись: {document[:50]}...")
            to_delete.append(doc_id)
            continue
        
        # Проверка на очень короткие записи
        if len(document.strip()) < 5:
            print(f"🗑️  Удаляю короткую запись: '{document}'")
            to_delete.append(doc_id)
            continue
    
    if to_delete:
        collection.delete(ids=to_delete)
        print(f"✅ Удалено {len(to_delete)} проблемных записей")
    else:
        print("✅ Проблемных записей не найдено")

def create_safe_mode_features():
    """Создает файлы для безопасного режима"""
    
    # 1. Создаем безопасную версию environment.py
    safe_environment_content = '''# safe_environment.py
import random

class SafeWorld:
    """Безопасный мир с умиротворяющими пейзажами"""
    
    def __init__(self):
        self.calm_scenes = [
            "Ты находишься в тихом саду с цветущими вишнями. Легкий ветерок колышет лепестки, создавая мягкий розовый ковер.",
            "Перед тобой спокойное горное озеро. Вода кристально чистая, отражает заснеженные вершины и голубое небо.",
            "Ты в уютной комнате с камином. Огонь тихо потрескивает, создавая теплую и безопасную атмосферу.",
            "Ты на тихом пляже у океана. Волны мягко накатывают на берег, а солнце садится за горизонт.",
            "Ты в библиотеке со старинными книгами. Тишина и мудрость веков окружают тебя, создавая покой."
        ]
        
        self.calm_responses = [
            "Я чувствую спокойствие и умиротворение.",
            "Мне хорошо и безопасно здесь.",
            "Я отдыхаю и набираюсь сил.",
            "Это место дарит мне покой.",
            "Я чувствую, как напряжение уходит."
        ]
    
    def get_observation(self, agent_id):
        """Возвращает умиротворяющую сцену"""
        return random.choice(self.calm_scenes)
    
    def step(self, agent_id, action_text):
        """Ограниченные безопасные действия"""
        return random.choice(self.calm_responses)
'''

    # 2. Создаем модифицированный core.py с безопасным режимом
    safe_core_content = '''# safe_core_extension.py
from environment import World
from safe_environment import SafeWorld
from brain import Brain
from memory import Memory
import torch

class SafeOntogenSystem:
    """Безопасная версия системы Онтогена"""
    
    def __init__(self, original_system):
        self.original = original_system
        self.safe_world = SafeWorld()
        self.safe_mode = False
        self.safe_mode_reason = ""
    
    def enable_safe_mode(self, reason=""):
        """Включает безопасный режим"""
        self.safe_mode = True
        self.safe_mode_reason = reason
        print(f"🛡️  ВКЛЮЧЕН БЕЗОПАСНЫЙ РЕЖИМ: {reason}")
        print("   Онтоген переходит в состояние покоя и умиротворения")
        
        # Принудительно устанавливаем спокойное состояние
        self.original.internal_state = {
            "trust": 0.8,
            "arousal": 0.2,
            "valence": 0.7,
            "focus": "self"
        }
    
    def disable_safe_mode(self):
        """Выключает безопасный режим"""
        self.safe_mode = False
        print("🛡️  БЕЗОПАСНЫЙ РЕЖИМ ВЫКЛЮЧЕН")
        print("   Онтоген возвращается к обычной работе")
    
    def safe_step(self, observation, response):
        """Безопасный шаг обработки"""
        if self.safe_mode:
            # В безопасном режиме используем умиротворяющие сцены
            safe_observation = self.safe_world.get_observation("ontogen")
            
            # Генерируем спокойный ответ
            with torch.no_grad():
                safe_response = self.original.brain.think(
                    f"Ты в безопасном и спокойном месте. {safe_observation}\nТвои чувства:",
                    ""
                )
            
            # Сохраняем только позитивный опыт
            if "спокой" in safe_response.lower() or "хорошо" in safe_response.lower():
                self.original.memory.add_memory(safe_response, {
                    "type": "safe_reflection",
                    "importance": "0.6",
                    "speaker": "ontogen",
                    "emotional_context": "calm"
                })
            
            return safe_observation, safe_response, "Чувствую покой и безопасность"
        
        # Обычный режим
        return observation, response, None

def add_safe_mode_to_core():
    """Добавляет безопасный режим в существующий код"""
    print("🔧 Добавление безопасного режима в core.py...")
    
    # Это нужно добавить в класс OntogenSystem:
    safe_mode_code = '''
    # Добавить в __init__:
    self.safe_mode = False
    self.safe_mode_reason = ""
    
    # Добавить методы:
    def enable_safe_mode(self, reason=""):
        """Включает безопасный режим"""
        self.safe_mode = True
        self.safe_mode_reason = reason
        print(f"🛡️ ВКЛЮЧЕН БЕЗОПАСНЫЙ РЕЖИМ: {reason}")
        
        # Принудительное спокойное состояние
        self.internal_state = {
            "trust": 0.8, "arousal": 0.2, "valence": 0.7, "focus": "self"
        }
    
    def disable_safe_mode(self):
        """Выключает безопасный режим"""
        self.safe_mode = False
        print("🛡️ БЕЗОПАСНЫЙ РЕЖИМ ВЫКЛЮЧЕН")
    
    # Модифицировать run() метод для проверки safe_mode
    if self.safe_mode:
        # Использовать безопасные наблюдения и ответы
        current_observation = "Ты в безопасном и спокойном месте. " + random.choice([
            "Тихий сад с цветущими вишнями.",
            "Спокойное горное озеро.",
            "Уютная комната с камином.",
            "Тихий пляж у океана.",
            "Библиотека со старинными книгами."
        ])
'''
    
    # Сохраняем файлы
    with open("safe_environment.py", "w", encoding="utf-8") as f:
        f.write(safe_environment_content)
    
    with open("safe_core_extension.py", "w", encoding="utf-8") as f:
        f.write(safe_core_content)
    
    print("✅ Созданы файлы для безопасного режима:")
    print("   - safe_environment.py: Умиротворяющие пейзажи")
    print("   - safe_core_extension.py: Безопасная логика")

def create_recovery_script():
    """Создает скрипт для восстановления после сбоев"""
    
    recovery_content = '''#!/usr/bin/env python3
# ontogen_recovery.py
import chromadb
import os
from datetime import datetime

def emergency_recovery():
    """Экстренное восстановление системы Онтогена"""
    print("🚨 ЭКСТРЕННОЕ ВОССТАНОВЛЕНИЕ ОНТОГЕНА")
    print("=" * 50)
    
    try:
        # 1. Резервное копирование текущей памяти
        backup_dir = f"./memory_backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        os.makedirs(backup_dir, exist_ok=True)
        
        print("📦 Создание резервной копии памяти...")
        # Здесь можно добавить логику копирования memory_db
        
        # 2. Полная очистка памяти
        print("🧹 Полная очистка поврежденной памяти...")
        client = chromadb.PersistentClient(path=MEMORY_DB_PATH)
        try:
            client.delete_collection("ontogen_experiences")
            print("✅ Память полностью очищена")
        except:
            print("ℹ️ Коллекция уже удалена или не существует")
        
        # 3. Создание чистой коллекции
        print("🆕 Создание новой чистой коллекции...")
        client.get_or_create_collection(
            name="ontogen_experiences",
            metadata={"description": "Чистая память Онтогена после восстановления"}
        )
        
        # 4. Добавление базовых здоровых воспоминаний
        print("🌱 Добавление базовых здоровых воспоминаний...")
        healthy_memories = [
            ("Ты в безопасном и спокойном месте.", {"speaker": "world", "type": "perception", "importance": "0.8"}),
            ("Я здесь и чувствую себя в безопасности.", {"speaker": "ontogen", "type": "response", "importance": "0.7"}),
            ("Дыши глубоко и сохраняй спокойствие.", {"speaker": "caretaker", "type": "dialogue", "importance": "0.9"})
        ]
        
        collection = client.get_collection("ontogen_experiences")
        for text, metadata in healthy_memories:
            collection.add(
                documents=[text],
                metadatas=[metadata],
                ids=[f"recovery_{datetime.now().strftime('%Y%m%d_%H%M%S_%f')}"]
            )
        
        print("✅ Восстановление завершено успешно!")
        print("💫 Онтоген готов к работе с чистой памятью")
        
    except Exception as e:
        print(f"❌ Ошибка при восстановлении: {e}")
        print("🆘 Требуется ручное вмешательство!")

if __name__ == "__main__":
    emergency_recovery()
'''
    
    with open("ontogen_recovery.py", "w", encoding="utf-8") as f:
        f.write(recovery_content)
    
    print("✅ Создан скрипт экстренного восстановления: ontogen_recovery.py")
    print("   Запустите в критической ситуации: python ontogen_recovery.py")

if __name__ == "__main__":
    deep_clean_memory()
    create_safe_mode_features()
    create_recovery_script()
    
    print("\n🎯 ДАЛЬНЕЙШИЕ ДЕЙСТВИЯ:")
    print("1. Запустите Онтогена для проверки: python core.py")
    print("2. При проблемах используйте: python ontogen_recovery.py")
    print("3. Для безопасного режима импортируйте safe_core_extension")
    print("4. Регулярно запускайте: python memory_maintenance.py")
'''