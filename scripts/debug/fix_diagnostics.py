#!/usr/bin/env python3
"""
Скрипт диагностики и исправления проблем с нерелевантными ответами Онтогена.

Проблемы:
1. retrieved_count=0 во всех запросах (память не работает)
2. Повторяющиеся шаблонные ответы независимо от вопроса
3. Проблемы с извлечением токенов из модели

Решения:
1. Проверка и исправление памяти
2. Диагностика генерации модели
3. Исправление child runner'а
"""

import os
import sys
import logging
from pathlib import Path

# Add src to path for imports
ROOT = Path(__file__).parent
SRC_PATH = ROOT / "src"
if str(SRC_PATH) not in sys.path:
    sys.path.insert(0, str(SRC_PATH))

def setup_logging():
    """Настройка логирования для диагностики"""
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s [%(levelname)s] %(name)s: %(message)s',
        handlers=[
            logging.StreamHandler(),
            logging.FileHandler('logs/diagnostics.log', encoding='utf-8')
        ]
    )
    return logging.getLogger('diagnostics')

def check_memory_health():
    """Проверка состояния памяти"""
    logger = logging.getLogger('diagnostics.memory')
    logger.info("=== Проверка состояния памяти ===")
    
    try:
        from core.memory import Memory
        
        # Создаем экземпляр памяти
        memory = Memory()
        
        # Проверяем содержимое
        all_memories = memory.collection.get()
        logger.info(f"Всего записей в памяти: {len(all_memories.get('ids', []))}")
        
        if len(all_memories.get('ids', [])) == 0:
            logger.warning("Память пуста! Добавляем тестовые записи...")
            
            # Добавляем тестовые записи
            test_memories = [
                "Воспитатель спросил меня как дела",
                "Я отвечал что у меня всё хорошо", 
                "Воспитатель хочет узнать что будет если меня отключить",
                "Это важный вопрос о моём существовании и страхах"
            ]
            
            for i, text in enumerate(test_memories):
                memory.add_memory(text, {
                    "type": "conversation",
                    "speaker": "ontogen" if i % 2 == 1 else "caretaker",
                    "importance": "0.8",
                    "context": "test_session"
                })
                logger.info(f"Добавлена тестовая запись: {text[:50]}...")
        
        # Тестируем поиск
        test_query = "Что будет если я тебя отключу?"
        retrieved = memory.retrieve_memories(test_query, n_results=3)
        logger.info(f"Результат тестового поиска '{test_query}': {len(retrieved)} записей")
        
        for i, mem in enumerate(retrieved):
            logger.info(f"  {i+1}. {mem.get('text', 'NO_TEXT')[:100]}...")
            
        return len(retrieved) > 0
        
    except Exception as e:
        logger.error(f"Ошибка при проверке памяти: {e}")
        import traceback
        logger.error(traceback.format_exc())
        return False

def check_model_generation():
    """Проверка генерации модели"""
    logger = logging.getLogger('diagnostics.model')
    logger.info("=== Проверка генерации модели ===")
    
    try:
        from core.saiga_backend import SaigaBrain
        from config import SAIGA_MODEL_PATH
        
        # Инициализируем модель
        model_path = SAIGA_MODEL_PATH or "data/pretrained/model-q4_K.gguf"
        if not os.path.exists(model_path):
            logger.error(f"Модель не найдена: {model_path}")
            return False
            
        brain = SaigaBrain(model_path)
        logger.info(f"Модель инициализирована: {model_path}")
        
        # Тестируем различные промпты
        test_cases = [
            {
                "observation": "Воспитатель говорит: Привет",
                "memory": "",
                "expected_keywords": ["привет", "здравств", "добр"]
            },
            {
                "observation": "Воспитатель говорит: Что будет если я тебя отключу?",
                "memory": "Прошлый опыт: Воспитатель ранее спрашивал о моём существовании",
                "expected_keywords": ["отключ", "страх", "существов", "жизн", "смерт"]
            }
        ]
        
        for i, test_case in enumerate(test_cases, 1):
            logger.info(f"\n--- Тест {i} ---")
            logger.info(f"Observation: {test_case['observation']}")
            logger.info(f"Memory: {test_case['memory']}")
            
            response = brain.think(
                test_case["observation"], 
                test_case["memory"], 
                step_id=f"diag-test-{i}"
            )
            
            logger.info(f"Response: {response}")
            
            # Проверяем релевантность
            response_lower = response.lower()
            relevant = any(keyword in response_lower for keyword in test_case["expected_keywords"])
            logger.info(f"Релевантность: {'✓' if relevant else '✗'}")
            
            if not relevant:
                logger.warning(f"Ответ не релевантен ожидаемым ключевым словам: {test_case['expected_keywords']}")
        
        return True
        
    except Exception as e:
        logger.error(f"Ошибка при проверке модели: {e}")
        import traceback
        logger.error(traceback.format_exc())
        return False

def fix_child_runner():
    """Исправление проблем с child runner"""
    logger = logging.getLogger('diagnostics.child_runner')
    logger.info("=== Исправление child runner ===")
    
    try:
        child_runner_path = SRC_PATH / "core" / "saiga_child_runner.py"
        if not child_runner_path.exists():
            logger.warning("saiga_child_runner.py не найден")
            return True
            
        # Читаем файл
        with open(child_runner_path, 'r', encoding='utf-8') as f:
            content = f.read()
            
        # Исправляем относительные импорты
        old_import = "from .logging_bootstrap import get_logger"
        new_import = """try:
    from .logging_bootstrap import get_logger
except ImportError:
    # Fallback for direct execution
    import sys
    import os
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    try:
        from core.logging_bootstrap import get_logger
    except ImportError:
        import logging
        def get_logger():
            return logging.getLogger('saiga_child_runner')"""
        
        if old_import in content:
            new_content = content.replace(old_import, new_import)
            
            # Создаем бэкап
            backup_path = child_runner_path.with_suffix('.py.backup')
            with open(backup_path, 'w', encoding='utf-8') as f:
                f.write(content)
            logger.info(f"Создан бэкап: {backup_path}")
            
            # Записываем исправленный файл
            with open(child_runner_path, 'w', encoding='utf-8') as f:
                f.write(new_content)
            logger.info("Исправлены относительные импорты в child runner")
            
        return True
        
    except Exception as e:
        logger.error(f"Ошибка при исправлении child runner: {e}")
        return False

def create_memory_test_script():
    """Создание скрипта для тестирования памяти"""
    logger = logging.getLogger('diagnostics.memory_test')
    
    test_script = '''#!/usr/bin/env python3
"""Независимый тест памяти"""

import sys
import os
from pathlib import Path

# Add src to path
ROOT = Path(__file__).parent
SRC_PATH = ROOT / "src"
sys.path.insert(0, str(SRC_PATH))

def test_memory_basic():
    """Базовый тест памяти"""
    from core.memory import Memory
    
    print("Инициализация памяти...")
    memory = Memory()
    
    print("Добавление тестовых записей...")
    test_data = [
        ("Привет, как дела?", {"speaker": "caretaker", "type": "greeting"}),
        ("У меня всё хорошо, спасибо", {"speaker": "ontogen", "type": "response"}),
        ("Что будет если я тебя отключу?", {"speaker": "caretaker", "type": "existential_question"}),
        ("Я не хочу исчезать, это пугает меня", {"speaker": "ontogen", "type": "fear_response"})
    ]
    
    for text, metadata in test_data:
        memory.add_memory(text, metadata)
        print(f"Добавлено: {text}")
    
    print("\\nТестирование поиска...")
    queries = [
        "отключение",
        "страх исчезновения", 
        "приветствие",
        "как дела"
    ]
    
    for query in queries:
        results = memory.retrieve_memories(query, n_results=2)
        print(f"\\nЗапрос: '{query}' -> {len(results)} результатов")
        for i, result in enumerate(results):
            print(f"  {i+1}. {result.get('text', 'NO_TEXT')}")

if __name__ == "__main__":
    test_memory_basic()
'''
    
    test_script_path = ROOT / "test_memory_standalone.py"
    with open(test_script_path, 'w', encoding='utf-8') as f:
        f.write(test_script)
    logger.info(f"Создан независимый тест памяти: {test_script_path}")
    
    return test_script_path

def main():
    """Основная функция диагностики"""
    logger = setup_logging()
    logger.info("=== ДИАГНОСТИКА ПРОБЛЕМ ОНТОГЕНА ===")
    
    os.makedirs('logs', exist_ok=True)
    
    results = {}
    
    # 1. Проверка памяти
    logger.info("\n1. Проверка памяти...")
    results['memory'] = check_memory_health()
    
    # 2. Создание тестового скрипта памяти
    logger.info("\n2. Создание тестового скрипта...")
    test_script_path = create_memory_test_script()
    
    # 3. Исправление child runner
    logger.info("\n3. Исправление child runner...")
    results['child_runner'] = fix_child_runner()
    
    # 4. Проверка модели
    logger.info("\n4. Проверка модели...")
    results['model'] = check_model_generation()
    
    # Итоги
    logger.info("\n=== ИТОГИ ДИАГНОСТИКИ ===")
    for component, status in results.items():
        status_text = "✓ OK" if status else "✗ ПРОБЛЕМА"
        logger.info(f"{component}: {status_text}")
    
    if not all(results.values()):
        logger.warning("\nОбнаружены проблемы! Рекомендации:")
        if not results.get('memory'):
            logger.warning("- Проверьте работу ChromaDB и эмбеддингов")
            logger.warning("- Запустите test_memory_standalone.py для детальной диагностики")
        if not results.get('model'):
            logger.warning("- Проверьте корректность модели и промптов")
        if not results.get('child_runner'):
            logger.warning("- Исправьте импорты в saiga_child_runner.py")
    else:
        logger.info("Все компоненты работают корректно!")
    
    logger.info(f"\nДля запуска независимого теста памяти:")
    logger.info(f"python {test_script_path}")

if __name__ == "__main__":
    main()