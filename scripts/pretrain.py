# pretrain.py
from src.core.brain import Brain  # type: ignore
import torch
from torch.utils.data import Dataset, DataLoader
import os

class TextDataset(Dataset):
    """Простой датасет для загрузки текстов из файлов"""
    def __init__(self, directory_path, tokenizer, max_length=512):
        self.tokenizer = tokenizer
        self.max_length = max_length
        self.texts = []
        
        # Читаем все .txt файлы в указанной директории
        for filename in os.listdir(directory_path):
            if filename.endswith('.txt'):
                with open(os.path.join(directory_path, filename), 'r', encoding='utf-8') as f:
                    content = f.read().strip()
                    # Разбиваем большой текст на более мелкие отрывки
                    chunks = [content[i:i+max_length] for i in range(0, len(content), max_length)]
                    self.texts.extend(chunks)
        
        print(f"Загружено {len(self.texts)} текстовых отрывков для обучения.")

    def __len__(self):
        return len(self.texts)

    def __getitem__(self, idx):
        text = self.texts[idx]
        # Токенизируем текст. Для предобучения нам не нужны attention_mask для простоты.
        encoding = self.tokenizer(
            text,
            max_length=self.max_length,
            padding='max_length',
            truncation=True,
            return_tensors='pt'
        )
        return encoding.input_ids.squeeze(), encoding.attention_mask.squeeze()

def main():
    # Инициализируем "мозг" и переводим его в режим обучения
    print("Инициализация модели для предобучения...")
    brain = Brain()
    brain.model.train()  # <-- КРИТИЧЕСКИ ВАЖНО: переводим модель в режим обучения
    
    # Путь к папке с текстами для обучения
    data_dir = "./training_data"
    
    # Создаём DataLoader
    dataset = TextDataset(data_dir, brain.tokenizer)
    dataloader = DataLoader(dataset, batch_size=2, shuffle=True) # Маленький batch_size из-за малой памяти
    
    # Настраиваем оптимизатор
    optimizer = torch.optim.AdamW(brain.model.parameters(), lr=5e-5)
    
    # Количество эпох (сколько раз модель увидит весь датасет)
    num_epochs = 10 
    
    print("Начинаем процесс предобучения...")
    for epoch in range(num_epochs):
        total_loss = 0
        for batch_idx, (input_ids, attention_mask) in enumerate(dataloader):
            # Обнуляем градиенты с прошлого шага
            optimizer.zero_grad()
            
            # Пропускаем данные через модель
            outputs = brain.model(
                input_ids=input_ids,
                attention_mask=attention_mask,
                labels=input_ids # Задача - предсказать следующий токен в этом же предложении
            )
            
            # Получаем ошибку (loss)
            loss = outputs.loss
            # Вычисляем градиенты
            loss.backward()
            # Делаем шаг оптимизации, обновляем веса модели
            optimizer.step()
            
            total_loss += loss.item()
            
            # Выводим лог каждые 10 батчей
            if batch_idx % 10 == 0:
                print(f"Эпоха [{epoch+1}/{num_epochs}], Батч [{batch_idx}/{len(dataloader)}], Loss: {loss.item():.4f}")
        
        avg_loss = total_loss / len(dataloader)
        print(f"Эпоха [{epoch+1}/{num_epochs}] завершена. Средний Loss: {avg_loss:.4f}")
    
    # Сохраняем предобученные веса модели
    print("Сохранение предобученной модели...")
    brain.model.save_pretrained("./pretrained_ontogen")
    brain.tokenizer.save_pretrained("./pretrained_ontogen")
    print("Предобучение завершено! Модель сохранена в папке './pretrained_ontogen'.")

if __name__ == "__main__":
    main()