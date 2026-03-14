"""Emergent Vocabulary Brain - словарь возникает из опыта.

Философия: Модель сама создаёт токены через кластеризацию паттернов.
Нет предзаданного словаря - только опыт взаимодействия.

Как работает:
1. Воспитатель: "Привет"
2. Модель видит буквы: [П, р, и, в, е, т]
3. Модель замечает паттерн: эти буквы часто идут вместе
4. Модель создаёт НОВЫЙ токен: token_42 = "Привет"
5. В следующий раз использует token_42 вместо 6 букв

Словарь растёт из опыта, не предзадан.
"""
import torch
import torch.nn as nn
from typing import Optional, List, Tuple
from collections import defaultdict
import numpy as np


class EmergentVocabularyBrain:
    """Модель, которая сама создаёт словарь через опыт.
    
    Начинает с букв (минимум), затем обнаруживает паттерны
    и создаёт новые токены автоматически.
    """
    
    def __init__(self, hidden_size: int = 256):
        """Инициализация с МИНИМАЛЬНЫМ словарём (только буквы).
        
        Args:
            hidden_size: Размер скрытого слоя
        """
        self.hidden_size = hidden_size
        
        # МИНИМАЛЬНЫЙ словарь: только буквы (не слова!)
        # Русский алфавит + пробел + знаки препинания
        base_chars = "абвгдеёжзийклмнопрстуфхцчшщъыьэюя АБВГДЕЁЖЗИЙКЛМНОПРСТУФХЦЧШЩЪЫЬЭЮЯ.,!?-"
        self.char_to_idx = {c: i for i, c in enumerate(base_chars)}
        self.idx_to_char = {i: c for c, i in self.char_to_idx.items()}
        self.next_char_idx = len(base_chars)
        
        # ЭМЕРДЖЕНТНЫЙ словарь: создаётся автоматически
        self.emergent_tokens = {}  # {token_id: "текст"}
        self.token_to_id = {}      # {"текст": token_id}
        self.next_token_id = 1000  # Начинаем с 1000 (после букв)
        
        # Статистика паттернов (для обнаружения новых токенов)
        self.pattern_frequency = defaultdict(int)  # {"Привет": 5, ...}
        self.pattern_threshold = 3  # Создаём токен после 3 повторений
        
        # Модель: работает с ЛЮБЫМИ токенами (буквы + эмерджентные)
        self.max_vocab = 10000
        self.embedding = nn.Embedding(self.max_vocab, hidden_size)
        self.rnn = nn.GRU(hidden_size, hidden_size, batch_first=True)
        self.output = nn.Linear(hidden_size, self.max_vocab)
        
        self.optimizer = torch.optim.Adam(
            list(self.embedding.parameters()) + 
            list(self.rnn.parameters()) + 
            list(self.output.parameters()),
            lr=0.001
        )
        
        self.hidden = None
        
        print("🧠 EmergentVocabularyBrain initialized")
        print(f"   Base chars: {len(self.char_to_idx)}")
        print(f"   Emergent tokens: 0 (will grow from experience)")
    
    def _tokenize(self, text: str) -> List[int]:
        """Токенизация: сначала пытаемся найти эмерджентные токены, 
        затем fallback на буквы.
        
        Пример:
        - Первый раз "Привет" → [П, р, и, в, е, т] (6 токенов)
        - После 3 повторений → [token_1042] (1 токен)
        """
        tokens = []
        i = 0
        
        while i < len(text):
            # Пытаемся найти самый длинный эмерджентный токен
            found = False
            for length in range(min(20, len(text) - i), 0, -1):
                substring = text[i:i+length]
                if substring in self.token_to_id:
                    # Нашли эмерджентный токен!
                    tokens.append(self.token_to_id[substring])
                    i += length
                    found = True
                    break
            
            if not found:
                # Fallback: используем букву
                char = text[i]
                if char in self.char_to_idx:
                    tokens.append(self.char_to_idx[char])
                else:
                    # Новая буква - добавляем в базовый словарь
                    if self.next_char_idx < 1000:
                        self.char_to_idx[char] = self.next_char_idx
                        self.idx_to_char[self.next_char_idx] = char
                        tokens.append(self.next_char_idx)
                        self.next_char_idx += 1
                i += 1
        
        return tokens
    
    def _detokenize(self, tokens: List[int]) -> str:
        """Преобразование токенов обратно в текст."""
        result = []
        for token_id in tokens:
            if token_id in self.emergent_tokens:
                # Эмерджентный токен
                result.append(self.emergent_tokens[token_id])
            elif token_id in self.idx_to_char:
                # Буква
                result.append(self.idx_to_char[token_id])
            else:
                result.append('?')
        return ''.join(result)
    
    def _discover_patterns(self, text: str):
        """Обнаружение паттернов и создание новых токенов.
        
        Алгоритм:
        1. Извлекаем n-граммы (2-10 символов)
        2. Считаем частоту
        3. Если паттерн встретился ≥3 раз → создаём токен
        """
        # Извлекаем n-граммы
        for length in range(2, 11):  # От 2 до 10 символов
            for i in range(len(text) - length + 1):
                ngram = text[i:i+length]
                
                # Пропускаем если только пробелы
                if ngram.strip():
                    self.pattern_frequency[ngram] += 1
        
        # Создаём токены для частых паттернов
        for pattern, freq in list(self.pattern_frequency.items()):
            if freq >= self.pattern_threshold and pattern not in self.token_to_id:
                # СОЗДАЁМ НОВЫЙ ТОКЕН!
                if self.next_token_id < self.max_vocab:
                    self.emergent_tokens[self.next_token_id] = pattern
                    self.token_to_id[pattern] = self.next_token_id
                    
                    print(f"✨ New token discovered: '{pattern}' (freq={freq}, id={self.next_token_id})")
                    
                    self.next_token_id += 1
    
    def think(self, observation: str, memory_context: str = '',
              internal_state: Optional[dict] = None, step_id: Optional[str] = None) -> str:
        """Генерация + обучение + обнаружение паттернов."""
        
        # 1. ОБНАРУЖЕНИЕ: ищем новые паттерны в наблюдении
        self._discover_patterns(observation)
        
        # 2. Токенизация (используя текущий словарь)
        input_tokens = self._tokenize(observation)
        if not input_tokens:
            return "..."
        
        # 3. Генерация
        with torch.no_grad():
            input_tensor = torch.tensor([input_tokens], dtype=torch.long)
            embedded = self.embedding(input_tensor)
            hidden, self.hidden = self.rnn(embedded, self.hidden)
            logits = self.output(hidden[:, -1, :])
            
            # Sampling
            temperature = 0.8
            probs = torch.softmax(logits / temperature, dim=-1)
            
            generated = []
            for _ in range(30):
                next_token = torch.multinomial(probs[0], 1).item()
                generated.append(next_token)
                
                # Стоп если пробел (пока простая эвристика)
                if next_token in self.idx_to_char and self.idx_to_char[next_token] == ' ':
                    if len(generated) > 3:  # Минимум 3 токена
                        break
                
                # Продолжаем
                input_tensor = torch.cat([input_tensor, torch.tensor([[next_token]])], dim=1)
                embedded = self.embedding(input_tensor)
                hidden, self.hidden = self.rnn(embedded, self.hidden)
                logits = self.output(hidden[:, -1, :])
                probs = torch.softmax(logits / temperature, dim=-1)
        
        response = self._detokenize(generated).strip()
        
        # 4. ОБУЧЕНИЕ: модель учится на опыте
        self._learn_from_experience(observation, response)
        
        # 5. ОБНАРУЖЕНИЕ: ищем паттерны в ответе
        self._discover_patterns(response)
        
        return response
    
    def _learn_from_experience(self, prompt: str, response: str):
        """Обучение предсказывать следующий токен."""
        full_text = prompt + " " + response
        tokens = self._tokenize(full_text)
        
        if len(tokens) < 2:
            return
        
        input_tokens = torch.tensor([tokens[:-1]], dtype=torch.long)
        target_tokens = torch.tensor([tokens[1:]], dtype=torch.long)
        
        embedded = self.embedding(input_tokens)
        hidden, _ = self.rnn(embedded)
        logits = self.output(hidden)
        
        loss = nn.functional.cross_entropy(
            logits.reshape(-1, self.max_vocab),
            target_tokens.reshape(-1)
        )
        
        self.optimizer.zero_grad()
        loss.backward()
        self.optimizer.step()
    
    def get_vocabulary_stats(self) -> dict:
        """Статистика словаря для мониторинга."""
        return {
            'base_chars': len(self.char_to_idx),
            'emergent_tokens': len(self.emergent_tokens),
            'total_vocab': len(self.char_to_idx) + len(self.emergent_tokens),
            'patterns_tracked': len(self.pattern_frequency),
            'top_patterns': sorted(
                self.pattern_frequency.items(), 
                key=lambda x: x[1], 
                reverse=True
            )[:10]
        }
    
    def set_generation_mode(self, mode: str):
        pass
    
    def get_generation_params(self, input_length: int, internal_state: Optional[dict] = None):
        return {'temperature': 0.8, 'max_new_tokens': 30}
    
    def clear_cache(self):
        self.hidden = None
