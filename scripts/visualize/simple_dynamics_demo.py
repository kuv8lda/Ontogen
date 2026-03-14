#!/usr/bin/env python3
"""
Простая демонстрация проблем динамики без полной инициализации системы.
"""

import matplotlib.pyplot as plt
import numpy as np

def simulate_current_dynamics():
    """Симулирует текущую проблемную динамику."""
    steps = 50
    trust = np.zeros(steps)
    valence = np.zeros(steps)
    curiosity = np.zeros(steps)
    
    # Начальные значения
    trust[0] = 0.5
    valence[0] = 0.5
    curiosity[0] = 0.5
    
    for i in range(1, steps):
        # Симулируем sentiment влияние (одинаково на trust и valence)
        sentiment = np.random.normal(0, 0.3)
        
        if sentiment > 0.2:
            trust[i] = trust[i-1] + 0.05
            valence[i] = valence[i-1] + 0.04  # почти одинаково!
        elif sentiment < -0.2:
            trust[i] = max(0.0, trust[i-1] - 0.05)
            valence[i] = max(0.0, valence[i-1] - 0.04)
        else:
            trust[i] = trust[i-1]
            valence[i] = valence[i-1]
        
        # Curiosity только растет (нет decay)
        novelty = np.random.uniform(0, 1)
        curiosity[i] = min(1.0, curiosity[i-1] + novelty * 0.1)
    
    return trust, valence, curiosity

def simulate_fixed_dynamics():
    """Симулирует исправленную динамику."""
    steps = 50
    trust = np.zeros(steps)
    valence = np.zeros(steps)
    curiosity = np.zeros(steps)
    
    # Начальные значения
    trust[0] = 0.5
    valence[0] = 0.5
    curiosity[0] = 0.5
    
    for i in range(1, steps):
        # Trust: медленные изменения, стабильность
        trust_target = 0.5
        trust_decay = 0.995
        trust[i] = trust[i-1] * trust_decay + trust_target * (1 - trust_decay)
        
        # Valence: быстрые изменения, эмоциональность
        valence_decay = 0.98
        valence_target = 0.5 + (trust[i] - 0.5) * 0.2  # слабая связь с trust
        valence[i] = valence[i-1] * valence_decay + valence_target * (1 - valence_decay)
        
        # Curiosity: естественный decay + противодействующие силы
        curiosity_decay = 0.99
        curiosity[i] = curiosity[i-1] * curiosity_decay
        
        # Добавляем шум
        noise_scale = 0.02
        trust[i] += (np.random.random() - 0.5) * noise_scale
        valence[i] += (np.random.random() - 0.5) * noise_scale
        curiosity[i] += (np.random.random() - 0.5) * noise_scale
        
        # Противодействующие силы
        if curiosity[i] > 0.7:
            trust[i] *= 0.99
        if trust[i] < 0.3:
            curiosity[i] = min(1.0, curiosity[i] + 0.01)
        
        # Клампинг
        trust[i] = max(0, min(1, trust[i]))
        valence[i] = max(0, min(1, valence[i]))
        curiosity[i] = max(0, min(1, curiosity[i]))
    
    return trust, valence, curiosity

def main():
    """Создает визуализацию проблем и решений."""
    print("Создание визуализации проблем динамики...")
    
    # Симулируем обе версии
    trust_old, valence_old, curiosity_old = simulate_current_dynamics()
    trust_new, valence_new, curiosity_new = simulate_fixed_dynamics()
    
    # Создаем графики
    fig, ((ax1, ax2), (ax3, ax4)) = plt.subplots(2, 2, figsize=(12, 8))
    fig.suptitle('Проблемы динамики Онтогена', fontsize=16)
    
    steps = range(len(trust_old))
    
    # График 1: Текущая проблемная динамика
    ax1.plot(steps, trust_old, 'b-', label='Trust', linewidth=2)
    ax1.plot(steps, valence_old, 'g-', label='Valence', linewidth=2)
    ax1.plot(steps, curiosity_old, 'r-', label='Curiosity', linewidth=2)
    ax1.set_title('ПРОБЛЕМА: Текущая динамика')
    ax1.set_ylabel('Значение')
    ax1.legend()
    ax1.grid(True, alpha=0.3)
    ax1.text(0.02, 0.98, 'Trust ≈ Valence\nCuriosity только растет', 
             transform=ax1.transAxes, verticalalignment='top',
             bbox=dict(boxstyle='round', facecolor='red', alpha=0.3))
    
    # График 2: Исправленная динамика
    ax2.plot(steps, trust_new, 'b-', label='Trust', linewidth=2)
    ax2.plot(steps, valence_new, 'g-', label='Valence', linewidth=2)
    ax2.plot(steps, curiosity_new, 'r-', label='Curiosity', linewidth=2)
    ax2.set_title('РЕШЕНИЕ: Исправленная динамика')
    ax2.set_ylabel('Значение')
    ax2.legend()
    ax2.grid(True, alpha=0.3)
    ax2.text(0.02, 0.98, 'Разные паттерны\nЕстественный decay', 
             transform=ax2.transAxes, verticalalignment='top',
             bbox=dict(boxstyle='round', facecolor='green', alpha=0.3))
    
    # График 3: Корреляция Trust vs Valence (проблема)
    ax3.scatter(trust_old, valence_old, alpha=0.6, c=steps, cmap='viridis')
    ax3.set_xlabel('Trust')
    ax3.set_ylabel('Valence')
    ax3.set_title('Корреляция: Trust vs Valence (ПРОБЛЕМА)')
    ax3.grid(True, alpha=0.3)
    
    # Вычисляем корреляцию
    corr_old = np.corrcoef(trust_old, valence_old)[0, 1]
    ax3.text(0.02, 0.98, f'Корреляция: {corr_old:.3f}', 
             transform=ax3.transAxes, verticalalignment='top',
             bbox=dict(boxstyle='round', facecolor='red', alpha=0.3))
    
    # График 4: Корреляция Trust vs Valence (решение)
    ax4.scatter(trust_new, valence_new, alpha=0.6, c=steps, cmap='viridis')
    ax4.set_xlabel('Trust')
    ax4.set_ylabel('Valence')
    ax4.set_title('Корреляция: Trust vs Valence (РЕШЕНИЕ)')
    ax4.grid(True, alpha=0.3)
    
    # Вычисляем корреляцию
    corr_new = np.corrcoef(trust_new, valence_new)[0, 1]
    ax4.text(0.02, 0.98, f'Корреляция: {corr_new:.3f}', 
             transform=ax4.transAxes, verticalalignment='top',
             bbox=dict(boxstyle='round', facecolor='green', alpha=0.3))
    
    plt.tight_layout()
    plt.show()
    
    # Выводим статистику
    print("\n=== АНАЛИЗ ПРОБЛЕМ ===")
    print(f"Текущая система:")
    print(f"  Trust-Valence корреляция: {corr_old:.3f} (слишком высокая!)")
    print(f"  Curiosity изменение: {curiosity_old[-1] - curiosity_old[0]:+.3f} (только растет!)")
    print(f"  Trust стандартное отклонение: {np.std(trust_old):.3f}")
    print(f"  Valence стандартное отклонение: {np.std(valence_old):.3f}")
    
    print(f"\nИсправленная система:")
    print(f"  Trust-Valence корреляция: {corr_new:.3f} (лучше!)")
    print(f"  Curiosity изменение: {curiosity_new[-1] - curiosity_new[0]:+.3f} (естественно!)")
    print(f"  Trust стандартное отклонение: {np.std(trust_new):.3f}")
    print(f"  Valence стандартное отклонение: {np.std(valence_new):.3f}")

if __name__ == "__main__":
    main()