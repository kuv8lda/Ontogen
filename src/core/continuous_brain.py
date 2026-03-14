"""Continuous Brain - обучение без дискретизации через непрерывные представления.

Философия: Нет словаря, нет токенов. Только непрерывные сигналы.
Звук → вектор → обработка → вектор → звук.
"""
import torch
import torch.nn as nn
from typing import Optional
import numpy as np


class ContinuousBrain:
    """Модель без словаря - работает с непрерывными векторами напрямую.
    
    Вход: сырой текст → непрерывный вектор (через autoencoder)
    Обработка: RNN/Transformer в непрерывном пространстве
    Выход: непрерывный вектор → текст (через decoder)
    
    Нет дискретизации, нет словаря, нет токенов.
    """
    
    def __init__(self, vector_dim: int = 256, hidden_size: int = 512):
        """Инициализация с НУЛЕВЫМИ знаниями.
        
        Args:
            vector_dim: Размерность непрерывного представления
            hidden_size: Размер скрытого состояния
        """
        self.vector_dim = vector_dim
        self.hidden_size = hidden_size
        
        # Encoder: текст → вектор (через char embeddings + pooling)
        # Это НЕ словарь - это непрерывное отображение
        self.char_encoder = nn.Sequential(
            nn.Linear(256, vector_dim),  # ASCII → вектор
            nn.ReLU(),
            nn.Linear(vector_dim, vector_dim)
        )
        
        # Процессор: вектор → вектор (RNN в непрерывном пространстве)
        self.processor = nn.GRU(vector_dim, hidden_size, batch_first=True)
        
        # Decoder: вектор → текст (через sampling)
        self.char_decoder = nn.Sequential(
            nn.Linear(hidden_size, vector_dim),
            nn.ReLU(),
            nn.Linear(vector_dim, 256)  # → ASCII probabilities
        )
        
        # Оптимизатор
        params = (list(self.char_encoder.parameters()) + 
                 list(self.processor.parameters()) + 
                 list(self.char_decoder.parameters()))
        self.optimizer = torch.optim.Adam(params, lr=0.001)
        
        # Скрытое состояние (память)
        self.hidden = None
        
        print("🧠 ContinuousBrain: NO VOCABULARY, continuous representations only")
    
    def _text_to_vector(self, text: str) -> torch.Tensor:
        """Текст → непрерывный вектор (без словаря).
        
        Каждый символ → one-hot (256 ASCII) → encoder → вектор.
        Затем pooling (mean) → один вектор для всего текста.
        """
        if not text:
            return torch.zeros(1, self.vector_dim)
        
        # Символы → one-hot
        chars = [min(ord(c), 255) for c in text[:100]]  # Ограничение длины
        one_hot = torch.zeros(len(chars), 256)
        for i, c in enumerate(chars):
            one_hot[i, c] = 1.0
        
        # Encode каждый символ
        encoded = self.char_encoder(one_hot)  # [len, vector_dim]
        
        # Pooling → один вектор
        pooled = encoded.mean(dim=0, keepdim=True)  # [1, vector_dim]
        
        return pooled
    
    def _vector_to_text(self, vector: torch.Tensor, max_len: int = 50) -> str:
        """Вектор → текст (через sampling, без словаря)."""
        text = []
        current = vector
        
        for _ in range(max_len):
            # Decode вектор → ASCII probabilities
            logits = self.char_decoder(current)  # [1, 256]
            probs = torch.softmax(logits, dim=-1)
            
            # Sample символ
            char_idx = torch.multinomial(probs[0], 1).item()
            
            # Стоп если перевод строки
            if char_idx == ord('\n'):
                break
            
            # Добавляем символ
            try:
                text.append(chr(char_idx))
            except:
                text.append('?')
            
            # Обновляем вектор (autoregressive)
            char_one_hot = torch.zeros(1, 256)
            char_one_hot[0, char_idx] = 1.0
            current = self.char_encoder(char_one_hot)
        
        return ''.join(text)
    
    def think(self, observation: str, memory_context: str = '',
              internal_state: Optional[dict] = None, step_id: Optional[str] = None) -> str:
        """Генерация через непрерывные представления."""
        
        # 1. Текст → вектор
        input_vector = self._text_to_vector(observation)
        
        # 2. Обработка через RNN (с памятью)
        output, self.hidden = self.processor(
            input_vector.unsqueeze(0),  # [1, 1, vector_dim]
            self.hidden
        )
        
        # 3. Вектор → текст
        response = self._vector_to_text(output[0, -1:, :])
        
        # 4. ОБУЧЕНИЕ: модель учится воспроизводить паттерны
        self._learn_from_experience(observation, response)
        
        return response
    
    def _learn_from_experience(self, prompt: str, response: str):
        """Обучение через reconstruction loss (без словаря)."""
        
        # Полная последовательность
        full_text = prompt + response
        
        # Encode
        input_vec = self._text_to_vector(full_text)
        
        # Process
        output, _ = self.processor(input_vec.unsqueeze(0))
        
        # Decode
        reconstructed_logits = self.char_decoder(output[0])
        
        # Target: оригинальные символы
        target_chars = [min(ord(c), 255) for c in full_text[:100]]
        target = torch.tensor(target_chars, dtype=torch.long)
        
        # Loss: reconstruction
        if len(target) > 0:
            loss = nn.functional.cross_entropy(
                reconstructed_logits[:len(target)],
                target
            )
            
            # Update
            self.optimizer.zero_grad()
            loss.backward()
            self.optimizer.step()
    
    def set_generation_mode(self, mode: str):
        pass
    
    def get_generation_params(self, input_length: int, internal_state: Optional[dict] = None):
        return {'temperature': 0.8, 'max_new_tokens': 50}
    
    def clear_cache(self):
        self.hidden = None
