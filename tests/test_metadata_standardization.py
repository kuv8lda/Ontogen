"""
Тесты для проверки стандартизации метаданных ChromaDB.
"""
import pytest
import os
import sys

# Добавляем путь к проекту
project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
sys.path.insert(0, project_root)


def test_metadata_structure_is_consistent():
    """Проверяет, что все метаданные имеют одинаковую структуру"""
    from src.core.memory import Memory
    
    memory = Memory()
    
    # Добавляем тестовые записи с разными ролями
    memory.add_memory("Тестовое воспоминание агента", {
        "type": "response",
        "importance": "0.7",
        "speaker": "ontogen"
    })
    
    memory.add_memory("Тестовое воспоминание воспитателя", {
        "type": "dialogue",
        "importance": "0.9",
        "speaker": "caretaker"
    })
    
    # Получаем все записи
    all_records = memory.collection.get()
    metadatas = all_records.get('metadatas', [])
    
    if metadatas and isinstance(metadatas[0], list):
        metadatas = metadatas[0]
    
    # Проверяем, что все метаданные имеют обязательные поля
    required_fields = ["timestamp", "type", "importance", "speaker"]
    
    for i, metadata in enumerate(metadatas):
        assert isinstance(metadata, dict), f"Метаданные записи {i} не являются словарём"
        
        for field in required_fields:
            assert field in metadata, f"Запись {i}: отсутствует обязательное поле '{field}'"
        
        # Проверяем типы
        assert isinstance(metadata["timestamp"], str), f"Запись {i}: timestamp должен быть строкой"
        assert isinstance(metadata["type"], str), f"Запись {i}: type должен быть строкой"
        assert isinstance(metadata["importance"], str), f"Запись {i}: importance должен быть строкой"
        assert isinstance(metadata["speaker"], str), f"Запись {i}: speaker должен быть строкой"


def test_metadata_speaker_values():
    """Проверяет, что speaker имеет только допустимые значения"""
    from src.core.memory import Memory
    
    memory = Memory()
    
    # Добавляем записи с разными speaker
    test_speakers = ["ontogen", "caretaker", "world"]
    
    for speaker in test_speakers:
        memory.add_memory(f"Тест для {speaker}", {
            "type": "perception",
            "importance": "0.5",
            "speaker": speaker
        })
    
    all_records = memory.collection.get()
    metadatas = all_records.get('metadatas', [])
    
    if metadatas and isinstance(metadatas[0], list):
        metadatas = metadatas[0]
    
    # Проверяем, что все speaker из допустимого набора
    valid_speakers = {"ontogen", "caretaker", "world"}
    
    for metadata in metadatas:
        speaker = metadata.get("speaker")
        assert speaker in valid_speakers, f"Недопустимое значение speaker: {speaker}"


def test_metadata_type_values():
    """Проверяет, что type имеет только допустимые значения"""
    from src.core.memory import Memory
    
    memory = Memory()
    
    # Добавляем записи с разными type
    test_types = [
        "perception",
        "response", 
        "dialogue",
        "action_result",
        "learning",
        "reflection"
    ]
    
    for mem_type in test_types:
        memory.add_memory(f"Тест для {mem_type}", {
            "type": mem_type,
            "importance": "0.5",
            "speaker": "ontogen"
        })
    
    all_records = memory.collection.get()
    metadatas = all_records.get('metadatas', [])
    
    if metadatas and isinstance(metadatas[0], list):
        metadatas = metadatas[0]
    
    # Проверяем, что все type из допустимого набора
    valid_types = {
        "perception", "response", "dialogue", 
        "action_result", "learning", "reflection",
        "safe_reflection"  # Дополнительный тип для безопасного режима
    }
    
    for metadata in metadatas:
        mem_type = metadata.get("type")
        assert mem_type in valid_types, f"Недопустимое значение type: {mem_type}"


def test_metadata_importance_format():
    """Проверяет, что importance имеет правильный формат"""
    from src.core.memory import Memory
    
    memory = Memory()
    
    # Добавляем записи с разными importance
    test_importances = ["0.0", "0.5", "0.7", "1.0"]
    
    for importance in test_importances:
        memory.add_memory(f"Тест для importance {importance}", {
            "type": "perception",
            "importance": importance,
            "speaker": "ontogen"
        })
    
    all_records = memory.collection.get()
    metadatas = all_records.get('metadatas', [])
    
    if metadatas and isinstance(metadatas[0], list):
        metadatas = metadatas[0]
    
    # Проверяем формат importance
    for metadata in metadatas:
        importance = metadata.get("importance")
        assert isinstance(importance, str), "importance должен быть строкой"
        
        # Проверяем, что можно преобразовать в float
        try:
            importance_float = float(importance)
            assert 0.0 <= importance_float <= 1.0, f"importance вне диапазона [0, 1]: {importance_float}"
        except ValueError:
            pytest.fail(f"importance не является числом: {importance}")


def test_optional_fields_presence():
    """Проверяет, что опциональные поля добавляются корректно"""
    from src.core.memory import Memory
    import uuid
    
    memory = Memory()
    
    # Уникальный текст с UUID для гарантии уникальности
    unique_id = str(uuid.uuid4())
    unique_text = f"Тест опциональных полей {unique_id}"
    
    # Добавляем запись с опциональными полями
    memory.add_memory(unique_text, {
        "type": "reflection",
        "importance": "0.9",
        "speaker": "ontogen",
        "emotional_context": "calm",
        "lesson_type": "insight"
    })
    
    # Получаем все записи
    all_records = memory.collection.get()
    documents = all_records.get('documents', [])
    metadatas = all_records.get('metadatas', [])
    
    if metadatas and isinstance(metadatas[0], list):
        metadatas = metadatas[0]
    if documents and isinstance(documents[0], list):
        documents = documents[0]
    
    # Проверяем, что хотя бы одна запись имеет опциональные поля
    found = False
    for metadata in metadatas:
        if metadata.get("type") == "reflection" and "lesson_type" in metadata and "emotional_context" in metadata:
            found = True
            assert metadata["emotional_context"] == "calm"
            assert metadata["lesson_type"] == "insight"
            break
    
    assert found, "Запись с опциональными полями не найдена в базе"
