"""Очистка памяти Онтогена - удаляет все воспоминания."""
import os
import shutil
from pathlib import Path

def clear_memory():
    """Удаляет базу данных памяти."""
    project_root = Path(__file__).parent.parent
    memory_db_path = project_root / "data" / "memory_db"
    
    if memory_db_path.exists():
        print(f"Удаляю память: {memory_db_path}")
        try:
            shutil.rmtree(memory_db_path)
            print("✅ Память очищена")
        except Exception as e:
            print(f"❌ Ошибка: {e}")
    else:
        print("Память уже пуста")

if __name__ == "__main__":
    confirm = input("Удалить ВСЮ память Онтогена? (yes/no): ")
    if confirm.lower() == "yes":
        clear_memory()
    else:
        print("Отменено")
