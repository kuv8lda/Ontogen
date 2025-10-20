"""
Утилита для стандартизации метаданных ChromaDB.

Проблема:
- Чётные ID (воспитатель) имеют 6 строк метаданных
- Нечётные ID (агент) имеют 7 строк метаданных
- Порядок строк различается

Решение:
Унифицировать структуру метаданных для всех записей.
"""
import sys
import os

# Добавляем корневую директорию проекта в путь
project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
sys.path.insert(0, project_root)

from src.core.memory import Memory
from config import MEMORY_DB_PATH
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def standardize_metadata_structure():
    """
    Стандартизирует структуру метаданных в ChromaDB.
    
    Унифицированная структура метаданных:
    {
        "timestamp": str,      # ISO формат
        "type": str,          # perception/response/dialogue/action_result/learning/reflection
        "importance": str,    # "0.0" - "1.0"
        "speaker": str,       # ontogen/caretaker/world
        "emotional_context": str (optional),  # calm/excited/curious/etc
        "lesson_type": str (optional),        # positive_causality/negative_causality/insight
        "sha1": str (optional)                # хэш для дедупликации
    }
    """
    logger.info("Начинаю стандартизацию метаданных ChromaDB...")
    
    try:
        # Создаём экземпляр памяти
        memory = Memory()
        
        # Получаем все записи
        all_records = memory.collection.get()
        
        if not all_records or not all_records.get('ids'):
            logger.warning("База данных пуста, нечего стандартизировать")
            return
        
        ids = all_records['ids']
        metadatas = all_records.get('metadatas', [])
        documents = all_records.get('documents', [])
        
        # Обрабатываем вложенные списки ChromaDB
        if ids and isinstance(ids[0], list):
            ids = ids[0]
        if metadatas and isinstance(metadatas[0], list):
            metadatas = metadatas[0]
        if documents and isinstance(documents[0], list):
            documents = documents[0]
        
        logger.info(f"Найдено {len(ids)} записей для обработки")
        
        updated_count = 0
        standardized_metadatas = []
        
        for i, (record_id, metadata, document) in enumerate(zip(ids, metadatas, documents)):
            if not isinstance(metadata, dict):
                metadata = {}
            
            # Создаём стандартизированную структуру
            standardized = {
                "timestamp": metadata.get("timestamp", ""),
                "type": metadata.get("type", "perception"),
                "importance": str(metadata.get("importance", "0.5")),
                "speaker": metadata.get("speaker", "ontogen")
            }
            
            # Добавляем опциональные поля если они есть
            if "emotional_context" in metadata:
                standardized["emotional_context"] = metadata["emotional_context"]
            
            if "lesson_type" in metadata:
                standardized["lesson_type"] = metadata["lesson_type"]
            
            if "sha1" in metadata:
                standardized["sha1"] = metadata["sha1"]
            
            standardized_metadatas.append(standardized)
            
            # Проверяем, изменились ли метаданные
            if metadata != standardized:
                updated_count += 1
        
        # Обновляем все записи одним батчем
        if updated_count > 0:
            logger.info(f"Обновляю {updated_count} записей...")
            
            # ChromaDB требует обновления через upsert
            memory.collection.upsert(
                ids=ids,
                documents=documents,
                metadatas=standardized_metadatas
            )
            
            logger.info(f"✓ Успешно стандартизировано {updated_count} записей")
        else:
            logger.info("Все записи уже имеют стандартизированную структуру")
        
        # Выводим статистику
        print("\n=== Статистика метаданных ===")
        
        # Подсчёт по типам
        type_counts = {}
        speaker_counts = {}
        
        for meta in standardized_metadatas:
            type_val = meta.get("type", "unknown")
            speaker_val = meta.get("speaker", "unknown")
            
            type_counts[type_val] = type_counts.get(type_val, 0) + 1
            speaker_counts[speaker_val] = speaker_counts.get(speaker_val, 0) + 1
        
        print("\nПо типам:")
        for type_name, count in sorted(type_counts.items()):
            print(f"  {type_name}: {count}")
        
        print("\nПо говорящим:")
        for speaker_name, count in sorted(speaker_counts.items()):
            print(f"  {speaker_name}: {count}")
        
        print(f"\nВсего записей: {len(ids)}")
        print(f"Обновлено: {updated_count}")
        
    except Exception as e:
        logger.error(f"Ошибка при стандартизации: {e}", exc_info=True)
        raise


def verify_standardization():
    """Проверяет, что все метаданные имеют стандартизированную структуру"""
    logger.info("Проверяю стандартизацию метаданных...")
    
    try:
        memory = Memory()
        all_records = memory.collection.get()
        
        if not all_records or not all_records.get('ids'):
            logger.info("База данных пуста")
            return True
        
        metadatas = all_records.get('metadatas', [])
        
        if metadatas and isinstance(metadatas[0], list):
            metadatas = metadatas[0]
        
        required_fields = ["timestamp", "type", "importance", "speaker"]
        issues = []
        
        for i, metadata in enumerate(metadatas):
            if not isinstance(metadata, dict):
                issues.append(f"Запись {i}: метаданные не являются словарём")
                continue
            
            # Проверяем наличие обязательных полей
            for field in required_fields:
                if field not in metadata:
                    issues.append(f"Запись {i}: отсутствует поле '{field}'")
            
            # Проверяем типы значений
            if "importance" in metadata and not isinstance(metadata["importance"], str):
                issues.append(f"Запись {i}: importance должен быть строкой")
        
        if issues:
            logger.warning(f"Найдено {len(issues)} проблем:")
            for issue in issues[:10]:  # Показываем первые 10
                logger.warning(f"  {issue}")
            if len(issues) > 10:
                logger.warning(f"  ... и ещё {len(issues) - 10} проблем")
            return False
        else:
            logger.info("✓ Все метаданные имеют стандартизированную структуру")
            return True
            
    except Exception as e:
        logger.error(f"Ошибка при проверке: {e}", exc_info=True)
        return False


if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="Стандартизация метаданных ChromaDB")
    parser.add_argument("--verify", action="store_true", help="Только проверить, не изменяя")
    parser.add_argument("--backup", action="store_true", help="Создать резервную копию перед изменением")
    
    args = parser.parse_args()
    
    if args.verify:
        success = verify_standardization()
        sys.exit(0 if success else 1)
    
    if args.backup:
        logger.info("Создаю резервную копию...")
        try:
            import shutil
            from datetime import datetime
            
            backup_dir = os.path.join(project_root, "memory_backups")
            os.makedirs(backup_dir, exist_ok=True)
            
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            backup_path = os.path.join(backup_dir, f"memory_db_backup_{timestamp}")
            
            shutil.copytree(MEMORY_DB_PATH, backup_path)
            logger.info(f"✓ Резервная копия создана: {backup_path}")
        except Exception as e:
            logger.error(f"Не удалось создать резервную копию: {e}")
            sys.exit(1)
    
    standardize_metadata_structure()
    verify_standardization()
