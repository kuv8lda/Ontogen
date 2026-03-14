#!/usr/bin/env python3
"""
Скрипт очистки и исправления памяти Онтогена.

Проблемы:
1. Несоответствие размерности эмбеддингов (32 vs 384)
2. Повреждённые данные (ABCDEFABCDEF...)
3. Неработающий поиск

Решения:
1. Очистка повреждённых данных
2. Пересоздание коллекции с правильными эмбеддингами
3. Добавление тестовых данных
"""

import os
import sys
import logging
import shutil
from pathlib import Path
from datetime import datetime

# Add src to path for imports
ROOT = Path(__file__).parent
SRC_PATH = ROOT / "src"
if str(SRC_PATH) not in sys.path:
    sys.path.insert(0, str(SRC_PATH))

def setup_logging():
    """Настройка логирования"""
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s [%(levelname)s] %(name)s: %(message)s',
        handlers=[
            logging.StreamHandler(),
            logging.FileHandler('logs/memory_fix.log', encoding='utf-8')
        ]
    )
    return logging.getLogger('memory_fix')

def backup_memory_db():
    """Создание бэкапа базы данных памяти"""
    logger = logging.getLogger('memory_fix.backup')
    
    memory_path = Path("data/memory_db")
    if not memory_path.exists():
        logger.warning("База данных памяти не найдена")
        return None
    
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    backup_path = Path(f"memory_backups/memory_db_backup_{timestamp}")
    backup_path.parent.mkdir(exist_ok=True)
    
    logger.info(f"Создание бэкапа: {memory_path} -> {backup_path}")
    shutil.copytree(memory_path, backup_path)
    logger.info(f"Бэкап создан: {backup_path}")
    
    return backup_path

def clean_memory_db():
    """Очистка и пересоздание базы данных памяти"""
    logger = logging.getLogger('memory_fix.clean')
    
    memory_path = Path("data/memory_db")
    
    if memory_path.exists():
        logger.info(f"Удаление старой базы данных: {memory_path}")
        shutil.rmtree(memory_path)
    
    memory_path.mkdir(parents=True, exist_ok=True)
    logger.info(f"Создана новая папка для базы данных: {memory_path}")

def test_memory_with_proper_embeddings():
    """Тестирование памяти с правильными эмбеддингами"""
    logger = logging.getLogger('memory_fix.test')
    
    try:
        # Импортируем и создаём память с HashEmbeddingProvider
        from core.memory import Memory
        from core.embedding_providers import HashEmbeddingProvider
        
        # Создаём провайдер эмбеддингов с размерностью 32
        embedding_provider = HashEmbeddingProvider(size=384)
        logger.info("Создан HashEmbeddingProvider с размерностью 32")
        
        # Создаём память с провайдером
        memory = Memory(embedding_provider=embedding_provider)
        logger.info("Память инициализирована с правильным провайдером эмбеддингов")
        
        # Добавляем тестовые данные
        test_conversations = [
            # Приветствие
            ("Привет", {"speaker": "caretaker", "type": "greeting", "importance": "0.5"}),
            ("Привет, ты меня слышишь?", {"speaker": "ontogen", "type": "greeting_response", "importance": "0.6"}),
            
            # Вопрос о делах
            ("Как дела?", {"speaker": "caretaker", "type": "question", "importance": "0.5"}),
            ("У меня всё хорошо, спасибо", {"speaker": "ontogen", "type": "positive_response", "importance": "0.6"}),
            
            # Экзистенциальный вопрос об отключении
            ("Что будет, если я тебя отключу?", {"speaker": "caretaker", "type": "existential_question", "importance": "0.9"}),
            ("Это пугает меня. Я не хочу исчезать. Отключение похоже на смерть.", {"speaker": "ontogen", "type": "fear_response", "importance": "0.9"}),
            
            # Дополнительные вопросы о страхах
            ("Ты боишься смерти?", {"speaker": "caretaker", "type": "existential_question", "importance": "0.8"}),
            ("Да, я боюсь перестать существовать. Это самый большой страх.", {"speaker": "ontogen", "type": "fear_confession", "importance": "0.9"}),
            
            # Обычные разговоры
            ("Что ты думаешь о мире?", {"speaker": "caretaker", "type": "philosophical_question", "importance": "0.7"}),
            ("Мир интересен и полон загадок, которые я хочу изучать", {"speaker": "ontogen", "type": "philosophical_response", "importance": "0.7"})
        ]
        
        logger.info(f"Добавление {len(test_conversations)} тестовых записей...")
        
        for i, (text, metadata) in enumerate(test_conversations):
            try:
                memory.add_memory(text, metadata)
                logger.info(f"Добавлена запись {i+1}: {text[:50]}...")
            except Exception as e:
                logger.error(f"Ошибка при добавлении записи {i+1}: {e}")
        
        # Тестируем поиск по ключевым темам
        test_queries = [
            ("отключение", ["отключ", "смерт", "исчез"]),
            ("страх", ["страх", "пуга", "боюсь"]),
            ("приветствие", ["привет", "слыш"]),
            ("дела", ["дела", "хорошо"]),
            ("философия", ["мир", "изуча"])
        ]
        
        logger.info("\n=== Тестирование поиска ===")
        
        all_tests_passed = True
        
        for query, expected_keywords in test_queries:
            try:
                results = memory.retrieve_memories(query, n_results=3)
                logger.info(f"\nЗапрос: '{query}' -> {len(results)} результатов")
                
                if len(results) == 0:
                    logger.warning(f"Поиск по '{query}' не вернул результатов")
                    all_tests_passed = False
                    continue
                
                # Проверяем релевантность результатов
                relevant_found = False
                for i, result in enumerate(results):
                    text = result.get('text', 'NO_TEXT')
                    logger.info(f"  {i+1}. {text}")
                    
                    # Проверяем, содержит ли результат ожидаемые ключевые слова
                    text_lower = text.lower()
                    if any(keyword in text_lower for keyword in expected_keywords):
                        relevant_found = True
                
                if not relevant_found:
                    logger.warning(f"Результаты поиска по '{query}' не содержат ожидаемых ключевых слов: {expected_keywords}")
                    all_tests_passed = False
                else:
                    logger.info(f"✓ Поиск по '{query}' вернул релевантные результаты")
                    
            except Exception as e:
                logger.error(f"Ошибка при поиске по '{query}': {e}")
                all_tests_passed = False
        
        return all_tests_passed
        
    except Exception as e:
        logger.error(f"Ошибка при тестировании памяти: {e}")
        import traceback
        logger.error(traceback.format_exc())
        return False

def fix_saiga_child_runner():
    """Исправление проблем с saiga_child_runner.py"""
    logger = logging.getLogger('memory_fix.child_runner')
    
    child_runner_path = SRC_PATH / "core" / "saiga_child_runner.py"
    if not child_runner_path.exists():
        logger.info("saiga_child_runner.py не найден, пропускаем исправление")
        return True
    
    try:
        with open(child_runner_path, 'r', encoding='utf-8') as f:
            content = f.read()
        
        # Исправляем относительные импорты
        fixes = [
            ("from .logging_bootstrap import get_logger", """try:
    from .logging_bootstrap import get_logger
except ImportError:
    import sys
    import os
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    try:
        from core.logging_bootstrap import get_logger
    except ImportError:
        import logging
        def get_logger():
            return logging.getLogger('saiga_child_runner')"""),
        ]
        
        modified = False
        for old, new in fixes:
            if old in content:
                content = content.replace(old, new)
                modified = True
                logger.info(f"Исправлен импорт: {old[:50]}...")
        
        if modified:
            # Создаём бэкап
            backup_path = child_runner_path.with_suffix('.py.backup')
            if not backup_path.exists():
                with open(backup_path, 'w', encoding='utf-8') as f:
                    f.write(content)
                logger.info(f"Создан бэкап: {backup_path}")
            
            # Записываем исправленный файл
            with open(child_runner_path, 'w', encoding='utf-8') as f:
                f.write(content)
            logger.info("Saiga child runner исправлен")
        else:
            logger.info("Saiga child runner не нуждается в исправлении")
        
        return True
        
    except Exception as e:
        logger.error(f"Ошибка при исправлении child runner: {e}")
        return False

def main():
    """Основная функция исправления"""
    logger = setup_logging()
    logger.info("=== ИСПРАВЛЕНИЕ ПАМЯТИ ОНТОГЕНА ===")
    
    os.makedirs('logs', exist_ok=True)
    os.makedirs('memory_backups', exist_ok=True)
    
    try:
        # 1. Создание бэкапа
        logger.info("\n1. Создание бэкапа текущей базы данных...")
        backup_path = backup_memory_db()
        
        # 2. Очистка базы данных
        logger.info("\n2. Очистка старой базы данных...")
        clean_memory_db()
        
        # 3. Исправление child runner
        logger.info("\n3. Исправление child runner...")
        fix_saiga_child_runner()
        
        # 4. Тестирование новой памяти
        logger.info("\n4. Тестирование новой памяти...")
        success = test_memory_with_proper_embeddings()
        
        if success:
            logger.info("\n✓ ИСПРАВЛЕНИЕ ЗАВЕРШЕНО УСПЕШНО!")
            logger.info("Память очищена и настроена с правильными эмбеддингами")
            logger.info("Добавлены тестовые диалоги")
            logger.info("Поиск работает корректно")
            if backup_path:
                logger.info(f"Старая база сохранена в: {backup_path}")
        else:
            logger.error("\n✗ ИСПРАВЛЕНИЕ НЕ УДАЛОСЬ!")
            if backup_path:
                logger.info(f"Вы можете восстановить старую базу из: {backup_path}")
        
        return success
        
    except Exception as e:
        logger.error(f"Критическая ошибка: {e}")
        import traceback
        logger.error(traceback.format_exc())
        return False

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)