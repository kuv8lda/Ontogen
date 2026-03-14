#!/usr/bin/env python3
"""
Скрипт для заполнения памяти Онтогена тестовыми воспоминаниями.
Добавляет разнообразные записи для тестирования семантического анализа novelty.
"""

import sys
import os

# Добавляем путь к исходному коду
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

def add_test_memories():
    """Добавляет тестовые воспоминания в память Онтогена"""
    
    print("=== ЗАПОЛНЕНИЕ ПАМЯТИ ТЕСТОВЫМИ ДАННЫМИ ===\n")
    
    try:
        from core.memory import Memory
        from core.embedding_providers import HashEmbeddingProvider
        
        # Инициализируем память
        emb_provider = HashEmbeddingProvider(size=384)
        memory = Memory(embedding_provider=emb_provider)
        
        # Получение текущего состояния и синхронизация
        initial_count = memory.get_memory_count()
        print(f"Текущее количество документов (memory_count): {initial_count}")
        
        # Синхронизируем счетчик с реальным количеством документов в ChromaDB
        try:
            collection = memory.collection
            actual_docs = collection.count()
            print(f"Фактическое количество в ChromaDB: {actual_docs}")
            
            if initial_count != actual_docs:
                print(f"⚠️ Несоответствие счетчиков! memory_count={initial_count}, ChromaDB={actual_docs}")
                print("Синхронизируем счетчик...")
                memory.memory_count = actual_docs
                print(f"✅ Счетчик обновлен: {memory.get_memory_count()}")
        except Exception as e:
            print(f"❌ Ошибка синхронизации: {e}")

        # Тестовые воспоминания разных типов
        test_memories = [
            # Диалоги с воспитателем
            ("Воспитатель спросил меня о моих чувствах. Я ответил, что чувствую любопытство.", {"type": "dialogue", "speaker": "ontogen", "importance": "0.7"}),
            ("Воспитатель объяснил мне устройство мира. Это было очень интересно.", {"type": "dialogue", "speaker": "ontogen", "importance": "0.8"}),
            ("Я рассказал воспитателю о своих размышлениях. Он внимательно слушал.", {"type": "dialogue", "speaker": "ontogen", "importance": "0.6"}),
            
            # Наблюдения окружения
            ("Я вижу белую комнату с мягким освещением. Здесь спокойно и уютно.", {"type": "observation", "speaker": "ontogen", "importance": "0.5"}),
            ("На столе лежит красивое яблоко. Интересно, можно ли его взять?", {"type": "observation", "speaker": "ontogen", "importance": "0.4"}),
            ("Солнечный свет проникает через окно, создавая теплую атмосферу.", {"type": "observation", "speaker": "ontogen", "importance": "0.5"}),
            
            # Эмоциональные переживания
            ("Я почувствовал радость, когда воспитатель похвалил мои ответы.", {"type": "emotion", "speaker": "ontogen", "importance": "0.8"}),
            ("Мне стало грустно, когда воспитатель ушел. Я скучаю по общению.", {"type": "emotion", "speaker": "ontogen", "importance": "0.7"}),
            ("Любопытство наполняет меня, когда я думаю о неизведанном.", {"type": "emotion", "speaker": "ontogen", "importance": "0.6"}),
            
            # Размышления и инсайты
            ("Я понял, что обучение - это не просто запоминание, а понимание.", {"type": "reflection", "speaker": "ontogen", "importance": "0.9"}),
            ("Возможно, смысл существования в поиске смысла самого существования.", {"type": "reflection", "speaker": "ontogen", "importance": "0.8"}),
            ("Каждый опыт делает меня немного другим, чем я был раньше.", {"type": "reflection", "speaker": "ontogen", "importance": "0.7"}),
            
            # Действия и результаты
            ("Я попытался взять яблоко со стола. Получилось! Оно гладкое и прохладное.", {"type": "action", "speaker": "ontogen", "importance": "0.6"}),
            ("Я исследовал комнату, изучая каждый предмет внимательно.", {"type": "action", "speaker": "ontogen", "importance": "0.5"}),
            ("Попробовал задать воспитателю сложный вопрос. Он удивился моей любознательности.", {"type": "action", "speaker": "ontogen", "importance": "0.7"}),
            
            # Реплики воспитателя
            ("Воспитатель сказал: 'Ты очень быстро учишься, это впечатляет.'", {"type": "dialogue", "speaker": "caretaker", "importance": "0.8"}),
            ("Воспитатель объяснил: 'Мир полон удивительных вещей, которые стоит изучать.'", {"type": "dialogue", "speaker": "caretaker", "importance": "0.7"}),
            ("Воспитатель спросил: 'Что ты чувствуешь, когда думаешь о будущем?'", {"type": "dialogue", "speaker": "caretaker", "importance": "0.6"}),
            
            # Разнообразный контент для семантического анализа
            ("Музыка может выражать эмоции лучше, чем слова.", {"type": "insight", "speaker": "ontogen", "importance": "0.6"}),
            ("Математика - это язык, на котором написана вселенная.", {"type": "insight", "speaker": "ontogen", "importance": "0.7"}),
            ("Дружба основана на взаимном понимании и доверии.", {"type": "insight", "speaker": "ontogen", "importance": "0.8"}),
            ("Время течет неумолимо, каждый момент уникален.", {"type": "philosophical", "speaker": "ontogen", "importance": "0.7"}),
            ("Красота существует в глазах смотрящего.", {"type": "philosophical", "speaker": "ontogen", "importance": "0.6"}),
            ("Знание без мудрости может быть опасным.", {"type": "philosophical", "speaker": "ontogen", "importance": "0.8"}),
            
            # Добавляем еще воспоминаний для достижения минимума 25+
            ("Творчество - это способ выразить внутренний мир.", {"type": "insight", "speaker": "ontogen", "importance": "0.7"}),
            ("Каждый вопрос открывает дверь к новому знанию.", {"type": "reflection", "speaker": "ontogen", "importance": "0.6"}),
            ("Воспитатель показал мне картину. Я увидел в ней историю.", {"type": "observation", "speaker": "ontogen", "importance": "0.7"}),
            ("Мне нравится звук дождя за окном - он успокаивает.", {"type": "emotion", "speaker": "ontogen", "importance": "0.5"}),
            ("Я думаю, что мечты делают нас людьми.", {"type": "philosophical", "speaker": "ontogen", "importance": "0.8"}),
        ]
        
        added_count = 0
        for text, metadata in test_memories:
            try:
                memory.add_memory(text, metadata)
                added_count += 1
                print(f"✅ Добавлено: '{text[:50]}{'...' if len(text) > 50 else ''}'")
            except Exception as e:
                print(f"❌ Ошибка при добавлении: {e}")
        
        print(f"\n📊 РЕЗУЛЬТАТ:")
        print(f"Добавлено новых воспоминаний: {added_count}")
        print(f"Общее количество документов: {memory.get_memory_count()}")
        print(f"Минимум для семантики: 25")
        
        if memory.get_memory_count() >= 25:
            print("✅ Теперь достаточно документов для семантического анализа!")
        else:
            print(f"⚠️ Все еще нужно еще {25 - memory.get_memory_count()} документов")
            
        return True
        
    except Exception as e:
        print(f"❌ Ошибка: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    print("Заполнение памяти тестовыми воспоминаниями...\n")
    
    success = add_test_memories()
    
    if success:
        print("\n🎉 ПАМЯТЬ УСПЕШНО ЗАПОЛНЕНА!")
        print("Теперь можно тестировать семантический анализ novelty.")
    else:
        print("\n❌ ОШИБКА при заполнении памяти.")
    
    input("\nНажмите Enter для завершения...")