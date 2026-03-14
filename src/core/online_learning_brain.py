"""Online Learning Brain - модель, которая учится в реальном времени.

Философия: Язык возникает из опыта, не предзадан.
Модель начинает с нуля и учится через взаимодействие.

Требует: PyTorch + transformers с gradient updates.
"""
import torch
import torch.nn as nn
from typing import Optional
import os


class OnlineLearningBrain:
    """Модель, которая обучается в реальном времени через опыт.
    
    Начинает с случайных весов (tabula rasa) и обновляется после каждого шага.
    """
    
    def __init__(self, vocab_size: int = 50000, hidden_size: int = 256, n_layers: int = 2):
        """Инициализация с НУЛЕВЫМИ знаниями.
        
        Args:
            vocab_size: Размер словаря (будет строиться динамически)
            hidden_size: Размер скрытого слоя
            n_layers: Количество слоёв трансформера
        """
        # Простой трансформер с СЛУЧАЙНЫМИ весами
        self.vocab_size = vocab_size
        self.hidden_size = hidden_size
        
        # Токенизатор строится динамически из опыта
        self.char_to_idx = {}
        self.idx_to_char = {}
        self.next_idx = 0
        
        # Модель: embedding + transformer + output
        self.embedding = nn.Embedding(vocab_size, hidden_size)
        self.transformer = nn.TransformerEncoder(
            nn.TransformerEncoderLayer(d_model=hidden_size, nhead=4, batch_first=True),
            num_layers=n_layers
        )
        self.output = nn.Linear(hidden_size, vocab_size)
        
        # Оптимизатор для online learning
        self.optimizer = torch.optim.Adam(
            list(self.embedding.parameters()) + 
            list(self.transformer.parameters()) + 
            list(self.output.parameters()),
            lr=0.001
        )
        
        # Контекст (кратковременная память)
        self.context_window = []
        self.max_context = 100
        
        print("🧠 OnlineLearningBrain initialized: TABULA RASA")
        print(f"   Vocab: {vocab_size}, Hidden: {hidden_size}, Layers: {n_layers}")
    
    def _tokenize(self, text: str) -> list[int]:
        """Динамическая токенизация - новые символы добавляются в словарь."""
        tokens = []
        for char in text:
            if char not in self.char_to_idx:
                # Новый символ - добавляем в словарь
                if self.next_idx < self.vocab_size:
                    self.char_to_idx[char] = self.next_idx
                    self.idx_to_char[self.next_idx] = char
                    self.next_idx += 1
                else:
                    # Словарь заполнен - используем UNK
                    char = '<UNK>'
                    if char not in self.char_to_idx:
                        continue
            tokens.append(self.char_to_idx[char])
        return tokens
    
    def _detokenize(self, tokens: list[int]) -> str:
        """Преобразование токенов обратно в текст."""
        return ''.join(self.idx_to_char.get(t, '?') for t in tokens)
    
    def think(self, observation: str, memory_context: str = '', 
              internal_state: Optional[dict] = None, step_id: Optional[str] = None) -> str:
        """Генерация ответа + обучение на опыте.
        
        Философия: Модель генерирует ответ, затем учится на нём через контекст.
        """
        # 1. Добавляем наблюдение в контекст
        full_input = f"{observation}\nОнтоген:"
        self.context_window.append(full_input)
        if len(self.context_window) > self.max_context:
            self.context_window.pop(0)
        
        # 2. Токенизация
        input_tokens = self._tokenize(full_input)
        if not input_tokens:
            return "..."
        
        # 3. Генерация (sampling)
        with torch.no_grad():
            input_tensor = torch.tensor([input_tokens], dtype=torch.long)
            embedded = self.embedding(input_tensor)
            hidden = self.transformer(embedded)
            logits = self.output(hidden[:, -1, :])
            
            # Sampling с температурой
            temperature = internal_state.get('temperature', 0.8) if internal_state else 0.8
            probs = torch.softmax(logits / temperature, dim=-1)
            
            # Генерируем до 50 токенов
            generated = []
            for _ in range(50):
                next_token = torch.multinomial(probs[0], 1).item()
                generated.append(next_token)
                
                # Стоп если встретили перевод строки
                if self.idx_to_char.get(next_token) == '\n':
                    break
                
                # Продолжаем генерацию
                input_tensor = torch.cat([input_tensor, torch.tensor([[next_token]])], dim=1)
                embedded = self.embedding(input_tensor)
                hidden = self.transformer(embedded)
                logits = self.output(hidden[:, -1, :])
                probs = torch.softmax(logits / temperature, dim=-1)
        
        response = self._detokenize(generated).strip()
        
        # 4. ОБУЧЕНИЕ: модель учится предсказывать свой же ответ
        # Это создаёт self-consistency - модель учится генерировать связный текст
        self._learn_from_experience(full_input, response)
        
        return response
    
    def _learn_from_experience(self, prompt: str, response: str):
        """Обучение на собственном опыте (self-supervised).
        
        Модель учится предсказывать следующий токен в последовательности.
        Это естественный способ обучения языку через опыт.
        """
        # Полная последовательность: prompt + response
        full_sequence = prompt + response
        tokens = self._tokenize(full_sequence)
        
        if len(tokens) < 2:
            return
        
        # Обучаем предсказывать следующий токен
        input_tokens = torch.tensor([tokens[:-1]], dtype=torch.long)
        target_tokens = torch.tensor([tokens[1:]], dtype=torch.long)
        
        # Forward pass
        embedded = self.embedding(input_tokens)
        hidden = self.transformer(embedded)
        logits = self.output(hidden)
        
        # Loss: cross-entropy (стандартное обучение языковых моделей)
        loss = nn.functional.cross_entropy(
            logits.reshape(-1, self.vocab_size),
            target_tokens.reshape(-1)
        )
        
        # Backward pass + update
        self.optimizer.zero_grad()
        loss.backward()
        self.optimizer.step()
    
    def set_generation_mode(self, mode: str):
        """Совместимость с Brain API."""
        pass
    
    def get_generation_params(self, input_length: int, internal_state: Optional[dict] = None):
        """Совместимость с Brain API."""
        return {
            'temperature': internal_state.get('temperature', 0.8) if internal_state else 0.8,
            'max_new_tokens': 50,
        }
    
    def clear_cache(self):
        """Очистка контекста (кратковременной памяти)."""
        self.context_window.clear()
    
    def save_checkpoint(self, path: str):
        """Сохранение состояния модели."""
        torch.save({
            'embedding': self.embedding.state_dict(),
            'transformer': self.transformer.state_dict(),
            'output': self.output.state_dict(),
            'optimizer': self.optimizer.state_dict(),
            'char_to_idx': self.char_to_idx,
            'idx_to_char': self.idx_to_char,
            'next_idx': self.next_idx,
        }, path)
        print(f"💾 Checkpoint saved: {path}")
    
    def load_checkpoint(self, path: str):
        """Загрузка состояния модели."""
        checkpoint = torch.load(path)
        self.embedding.load_state_dict(checkpoint['embedding'])
        self.transformer.load_state_dict(checkpoint['transformer'])
        self.output.load_state_dict(checkpoint['output'])
        self.optimizer.load_state_dict(checkpoint['optimizer'])
        self.char_to_idx = checkpoint['char_to_idx']
        self.idx_to_char = checkpoint['idx_to_char']
        self.next_idx = checkpoint['next_idx']
        print(f"📂 Checkpoint loaded: {path}")
