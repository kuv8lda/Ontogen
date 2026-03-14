"""Тест logprobs для llama-cpp-python.

Проверяет, возвращает ли модель logprobs при запросе.
"""

import sys
import os

# Add src to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

def test_logprobs():
    """Тестирует возврат logprobs от llama-cpp-python."""
    
    print("=" * 60)
    print("ТЕСТ LOGPROBS")
    print("=" * 60)
    print()
    
    # Импортируем модель
    try:
        from llama_cpp import Llama
    except ImportError:
        print("❌ llama-cpp-python не установлен")
        return
    
    # Находим модель
    model_path = None
    for candidate in [
        'data/pretrained/model-q4_K.gguf',
        'data/pretrained/model.gguf',
    ]:
        if os.path.exists(candidate):
            model_path = candidate
            break
    
    if not model_path:
        print("❌ Модель не найдена")
        return
    
    print(f"Загружаем модель: {model_path}")
    
    # Загружаем с logits_all=True (требуется для logprobs)
    model = Llama(model_path=model_path, n_ctx=512, logits_all=True)
    
    print("✅ Модель загружена")
    print()
    
    # Тест 1: Простой вызов с logprobs=True
    print("Тест 1: model(..., logprobs=True)")
    result = model("Привет", max_tokens=10, logprobs=True)
    
    print(f"Тип результата: {type(result)}")
    print(f"Ключи: {result.keys() if isinstance(result, dict) else 'N/A'}")
    
    if isinstance(result, dict) and 'choices' in result:
        choice = result['choices'][0]
        print(f"Ключи choice: {choice.keys()}")
        
        if 'logprobs' in choice:
            logprobs = choice['logprobs']
            print(f"✅ logprobs присутствует: {type(logprobs)}")
            
            if isinstance(logprobs, dict):
                print(f"   Ключи logprobs: {logprobs.keys()}")
                
                if 'token_logprobs' in logprobs:
                    tl = logprobs['token_logprobs']
                    print(f"   ✅ token_logprobs: {len(tl)} токенов")
                    print(f"   Первые 3: {tl[:3]}")
                else:
                    print("   ❌ token_logprobs отсутствует")
            else:
                print(f"   ❌ logprobs не dict: {logprobs}")
        else:
            print("❌ logprobs отсутствует в choice")
    else:
        print("❌ Неожиданный формат результата")
    
    print()
    print("=" * 60)
    print("РЕКОМЕНДАЦИИ:")
    print("=" * 60)
    
    if isinstance(result, dict) and 'choices' in result:
        choice = result['choices'][0]
        if 'logprobs' in choice and choice['logprobs']:
            print("✅ logprobs работают! Проблема в другом месте")
        else:
            print("❌ logprobs НЕ возвращаются")
            print()
            print("Возможные причины:")
            print("1. Версия llama-cpp-python не поддерживает logprobs")
            print("2. Модель не поддерживает logprobs")
            print("3. Нужен параметр logprobs=N (число токенов)")
            print()
            print("Попробуйте:")
            print("  pip install --upgrade llama-cpp-python")

if __name__ == '__main__':
    test_logprobs()
