# test_memory.py
from src.core.memory import Memory

def test_memory():
    print("🧪 Тестирование памяти Онтогена")
    print("=" * 40)
    
    # Создаем экземпляр памяти
    memory = Memory()
    
    # Добавляем тестовые данные
    test_data = [
        ("Ты в белой комнате с мягким светом.", {"speaker": "world", "type": "perception"}),
        ("Привет, Онтоген.", {"speaker": "caretaker", "type": "dialogue"}),
        ("Я здесь.", {"speaker": "ontogen", "type": "response"}),
        ("Видишь яблоко на столе?", {"speaker": "caretaker", "type": "dialogue"}),
        ("Да, вижу яблоко.", {"speaker": "ontogen", "type": "response"}),
    ]
    
    for text, metadata in test_data:
        memory_id = memory.add_memory(text, metadata)
        print(f"✅ Добавлено: {text} ({metadata['speaker']})")
    
    print(f"\n📊 Всего воспоминаний: {memory.memory_count}")
    
    # Тестируем поиск
    print("\n🔍 Поиск релевантных воспоминаний для 'яблоко':")
    results = memory.retrieve_memories("яблоко", 2)
    for i, result in enumerate(results):
        print(f"   {i+1}. {result['text']} (speaker: {result['metadata'].get('speaker', 'unknown')})")
    
    print("\n📋 Последние воспоминания:")
    recent = memory.get_recent_memories(3)
    for i, mem in enumerate(recent):
        print(f"   {i+1}. {mem['text']} ({mem['metadata'].get('speaker', 'unknown')})")

if __name__ == "__main__":
    test_memory()