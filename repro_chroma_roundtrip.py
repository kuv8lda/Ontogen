from src.core.memory_adapters import ChromaMemoryAdapter

def main():
    print("=== Chroma roundtrip repro ===")
    mem = ChromaMemoryAdapter()  # Использует значения по умолчанию
    text_in = "Тестовое воспоминание"
    mid = mem.add_memory(text_in)
    print("Added id:", mid)
    recent = mem.get_recent_memories(1)
    print("Raw recent list:", recent)
    if recent:
        text_out = recent[0].get('text')
        print("Stored text:", repr(text_out))
        print("Starts with 'Тестовое'?:", bool(text_out and text_out.startswith("Тестовое")))
        if text_out and not text_out.startswith("Тестовое"):
            print("MISMATCH! Length in/out:", len(text_in), len(text_out))
            # Показываем посимвольно чтобы увидеть искажения
            for i, (cin, cout) in enumerate(zip(text_in, text_out)):
                if cin != cout:
                    print(f"Diff at {i}: expected {repr(cin)}, got {repr(cout)}")
            if len(text_out) > len(text_in):
                print("Extra tail:", repr(text_out[len(text_in):]))
    else:
        print("No recent memories returned")

if __name__ == "__main__":
    main()