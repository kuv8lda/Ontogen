# Улучшенная система фильтрации для Онтогена

class ResponseFilter:
    """Класс для фильтрации и валидации ответов модели"""
    
    @staticmethod
    def is_valid_response(response):
        """
        Проверяет, является ли ответ валидным для отображения пользователю
        Возвращает True если ответ осмысленный, False если нужно показать fallback
        """
        if not response or not response.strip():
            return False
        
        response = response.strip()
        
        # 1. Проверка на минимальную длину
        if len(response) < 2:
            return False
        
        # 2. Проверка на поврежденные Unicode символы (U+0080 - U+00FF)
        if any(0x80 <= ord(c) <= 0xff for c in response):
            return False
        
        # 3. Проверка на чисто знаки препинания (без букв/цифр)
        import re
        if not re.search(r'[а-яА-Яa-zA-Z0-9]', response):
            return False
        
        # 4. Проверка на повторяющиеся паттерны (например, "аааа", "....")
        if ResponseFilter._has_repetitive_pattern(response):
            return False
        
        # 5. Проверка на известные бессмысленные паттерны
        meaningless_patterns = [
            "Я размышляю...",  # Уже обрабатывается отдельно
            "...",
            "..",
            ".,",
            ",.",
            " .",
            " ,"
        ]
        
        if response.lower() in meaningless_patterns:
            return False
        
        return True
    
    @staticmethod
    def is_valid_memory_text(text):
        """
        Проверяет, является ли текст валидным для сохранения в память
        Более строгая проверка чем для отображения пользователю
        """
        if not ResponseFilter.is_valid_response(text):
            return False
        
        text = text.strip()
        
        # Дополнительные проверки для памяти:
        # 1. Минимальная длина для сохранения в память
        if len(text) < 3:
            return False
        
        # 2. Проверка на осмысленность (должен содержать хотя бы одно слово)
        import re
        words = re.findall(r'\b[а-яА-Яa-zA-Z]{2,}\b', text)
        if not words:
            return False
        
        # 3. Проверка на слишком много специальных символов
        special_chars = len(re.findall(r'[^\w\s]', text))
        if special_chars > len(text) / 2:
            return False
            
        return True
    
    @staticmethod
    def _has_repetitive_pattern(text, min_repetition=3):
        """
        Проверяет наличие повторяющихся паттернов в тексте
        """
        import re
        
        # Проверка повторяющихся символов
        if re.search(r'(.)\1{%d,}' % (min_repetition - 1), text):
            return True
        
        # Проверка повторяющихся коротких слов/слогов
        words = text.split()
        if len(words) >= 2:
            # Если все слова одинаковые
            if len(set(words)) == 1 and len(words) >= min_repetition:
                return True
        
        return False
    
    @staticmethod
    def clean_response(response, prompt=""):
        """
        Очищает ответ модели и возвращает fallback если нужно
        """
        if ResponseFilter.is_valid_response(response):
            return response
        else:
            return "Я размышляю..."

# Пример использования
if __name__ == "__main__":
    test_cases = [
        "Привет!",  # Хороший ответ
        "Да.",  # Хороший (короткий но осмысленный)
        ".",  # Плохой (только знак препинания)
        "аааа",  # Плохой (повторяющиеся символы)
        "Я размышляю...",  # Плохой (fallback паттерн)
        "за:ниларине",  # Плохой (поврежденные символы)
        "Вижу яблоко на столе",  # Хороший
        "..",  # Плохой
        "Да, вижу!",  # Хороший
    ]
    
    print("Тестирование фильтра ответов:")
    print("=" * 50)
    
    for test in test_cases:
        is_valid = ResponseFilter.is_valid_response(test)
        memory_valid = ResponseFilter.is_valid_memory_text(test)
        cleaned = ResponseFilter.clean_response(test)
        
        print(f"'{test}' -> Отображение: {'✅' if is_valid else '❌'} | Память: {'✅' if memory_valid else '❌'} | Очищенный: '{cleaned}'")
